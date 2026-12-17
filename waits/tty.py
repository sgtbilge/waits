"""Terminal and display I/O emulation for Stanford WAITS.

Supports interactive POSIX TTYs, non-interactive/piped I/O (unit tests &
waits_app.py), optional uppercase-only TTY mode, optional baud pacing
(110/300/1200/9600), Unicode SAIL glyph vs ASCII rendering, and the WAITS
Data Disc / III status wholine.
"""

from __future__ import annotations

import codecs
import os
import signal
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, TextIO, Union

from waits.sail_chars import render_for_terminal

try:
    import termios
    import tty as posix_tty
except ImportError:  # pragma: no cover (non-POSIX)
    termios = None  # type: ignore[assignment]
    posix_tty = None  # type: ignore[assignment]


@dataclass
class CompletionResult:
    """Result returned by a context-aware Tab completer."""

    replace_start: int
    matches: List[str]
    append_space: bool = False
    display_matches: Optional[List[str]] = None


Completer = Callable[[str], Optional[CompletionResult]]


def longest_common_prefix(items: Sequence[str]) -> str:
    """Return the longest common prefix of a non-empty sequence of strings."""
    if not items:
        return ""
    prefix = items[0]
    for item in items[1:]:
        limit = min(len(prefix), len(item))
        i = 0
        while i < limit and prefix[i] == item[i]:
            i += 1
        prefix = prefix[:i]
        if not prefix:
            break
    return prefix


def format_completion_columns(items: Sequence[str], max_width: int = 72) -> str:
    """Format completion candidates in columns fitting within max_width."""
    if not items:
        return ""
    col_width = max(len(x) for x in items) + 2
    cols = max(1, max_width // col_width)
    rows = (len(items) + cols - 1) // cols
    lines: List[str] = []
    for r in range(rows):
        row_parts: List[str] = []
        for c in range(cols):
            idx = c * rows + r
            if idx >= len(items):
                continue
            item = items[idx]
            if c < cols - 1 and (c + 1) * rows + r < len(items):
                row_parts.append(item.ljust(col_width))
            else:
                row_parts.append(item)
        lines.append("".join(row_parts).rstrip())
    return "\n".join(lines)


def _apply_inline_replacement(
    stdout: TextIO,
    buf: List[str],
    replace_start: int,
    new_tail: str,
) -> None:
    """Replace buf[replace_start:] with new_tail using minimal \\b \\b + plain text."""
    old_tail = "".join(buf[replace_start:])
    common = 0
    limit = min(len(old_tail), len(new_tail))
    while common < limit and old_tail[common] == new_tail[common]:
        common += 1
    erase_count = len(old_tail) - common
    if erase_count > 0:
        stdout.write("\b \b" * erase_count)
    suffix = new_tail[common:]
    if suffix:
        stdout.write(suffix)
    stdout.flush()
    buf[replace_start:] = list(new_tail)


def _handle_tab_completion(
    stdout: TextIO,
    buf: List[str],
    redraw_prompt: str,
    completer: Completer,
    last_was_tab: bool,
) -> bool:
    """Execute bash/zsh-style Tab completion; returns updated last_was_tab."""
    line = "".join(buf)
    try:
        res = completer(line)
    except Exception:
        res = None

    if res is None or not res.matches:
        stdout.write("\a")
        stdout.flush()
        return False

    matches = res.matches
    replace_start = max(0, min(len(buf), res.replace_start))
    old_tail = "".join(buf[replace_start:])

    if len(matches) == 1:
        target = matches[0]
        if res.append_space and not target.endswith((":", "[", ",", "(", "/", " ")):
            target += " "
        _apply_inline_replacement(stdout, buf, replace_start, target)
        return False

    lcp = longest_common_prefix(matches)
    if len(lcp) > len(old_tail) or (lcp != old_tail and len(lcp) == len(old_tail) and not last_was_tab):
        _apply_inline_replacement(stdout, buf, replace_start, lcp)
        stdout.write("\a")
        stdout.flush()
        return True

    if not last_was_tab:
        stdout.write("\a")
        stdout.flush()
        return True

    items = res.display_matches if res.display_matches else matches
    listing = format_completion_columns(items, max_width=72)
    stdout.write("\n" + listing + "\n" + redraw_prompt + "".join(buf))
    stdout.flush()
    return False


def _read_byte_retry(fd: int) -> bytes:
    """Read a single byte from fd, retrying if interrupted by a signal."""
    while True:
        try:
            return os.read(fd, 1)
        except InterruptedError:
            continue


def read_interactive_line(
    stdin: TextIO,
    stdout: TextIO,
    *,
    uppercase: bool = False,
    redraw_prompt: str = "",
    completer: Optional[Completer] = None,
    autocomplete_enabled: Union[bool, Callable[[], bool]] = False,
) -> str:
    """Read a line from an interactive POSIX TTY with UTF-8 SAIL glyph & Tab completion support."""
    if termios is None or posix_tty is None:
        line = stdin.readline()
        if line == "":
            raise EOFError()
        line = line.rstrip("\r\n")
        return line.upper() if uppercase else line

    try:
        fd = stdin.fileno()
        old_settings = termios.tcgetattr(fd)
    except Exception:
        line = stdin.readline()
        if line == "":
            raise EOFError()
        line = line.rstrip("\r\n")
        return line.upper() if uppercase else line

    buf: List[str] = []
    decoder = codecs.getincrementaldecoder("utf-8")(errors="ignore")
    last_was_tab = False
    try:
        new_settings = termios.tcgetattr(fd)
        new_settings[3] &= ~(termios.ICANON | termios.ECHO)
        new_settings[6][termios.VMIN] = 1
        new_settings[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSADRAIN, new_settings)

        while True:
            raw_b = _read_byte_retry(fd)
            if not raw_b:
                raise EOFError()
            decoded = decoder.decode(raw_b, final=False)
            if not decoded:
                continue

            for ch in decoded:
                code = ord(ch)

                if ch in ("\r", "\n"):
                    stdout.write("\n")
                    stdout.flush()
                    return "".join(buf)
                if code == 3:  # Ctrl-C
                    raise KeyboardInterrupt()
                if code == 4:  # Ctrl-D
                    if not buf:
                        stdout.write("\n")
                        stdout.flush()
                        raise EOFError()
                    last_was_tab = False
                    continue
                if code == 9:  # Tab
                    enabled = (
                        autocomplete_enabled()
                        if callable(autocomplete_enabled)
                        else bool(autocomplete_enabled)
                    )
                    if enabled and completer is not None:
                        last_was_tab = _handle_tab_completion(
                            stdout, buf, redraw_prompt, completer, last_was_tab
                        )
                    else:
                        last_was_tab = False
                        buf.append("\t")
                        stdout.write("\t")
                        stdout.flush()
                    continue
                if code in (8, 127):  # Backspace / Delete
                    last_was_tab = False
                    if buf:
                        buf.pop()
                        stdout.write("\b \b")
                        stdout.flush()
                    continue
                if code == 21:  # Ctrl-U: clear line
                    last_was_tab = False
                    if buf:
                        stdout.write("\b \b" * len(buf))
                        stdout.flush()
                        buf.clear()
                    continue
                if code == 23:  # Ctrl-W: delete previous word
                    last_was_tab = False
                    erased = 0
                    while buf and buf[-1] == " ":
                        buf.pop()
                        erased += 1
                    while buf and buf[-1] != " ":
                        buf.pop()
                        erased += 1
                    if erased:
                        stdout.write("\b \b" * erased)
                        stdout.flush()
                    continue
                if code == 27:  # Escape sequence (e.g., arrow keys) — discard cleanly
                    last_was_tab = False
                    try:
                        nxt = _read_byte_retry(fd)
                        if nxt == b"[":
                            while True:
                                seq = _read_byte_retry(fd)
                                if not seq or (0x40 <= seq[0] <= 0x7E):
                                    break
                    except Exception:
                        pass
                    continue
                if code < 32:
                    last_was_tab = False
                    continue

                last_was_tab = False
                out_ch = ch.upper() if uppercase else ch
                buf.append(out_ch)
                stdout.write(out_ch)
                stdout.flush()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


class WAITSInterrupt(Exception):
    """Raised when the user presses Ctrl-C (CALL / break) during execution."""


def format_wholine(
    ppn: str,
    job_num: int = 14,
    line: str = "DD07",
    prog: str = "MONITOR",
    load: float = 1.42,
    disk_ops: int = 0,
) -> str:
    """Format an authentic SAIL Data Disc / III top status wholine."""
    t_str = time.strftime("%H:%M")
    return (
        f"[JOB {job_num:02d} {ppn:<9} {line:<4} {prog:<8} "
        f"LOAD {load:4.2f}  DK:{disk_ops:03d}  {t_str}]"
    )


class Terminal:
    """Abstraction over WAITS terminal I/O."""

    def __init__(
        self,
        stdin: Optional[TextIO] = None,
        stdout: Optional[TextIO] = None,
        *,
        tty_uppercase: bool = False,
        baud: int = 0,
        line_name: str = "DD07",
        use_sail_chars: bool = True,
        show_wholine: bool = True,
        autocomplete: bool = False,
    ) -> None:
        self.stdin: TextIO = stdin if stdin is not None else sys.stdin
        self.stdout: TextIO = stdout if stdout is not None else sys.stdout
        self.tty_uppercase = tty_uppercase
        self.baud = max(0, int(baud))
        self.line_name = line_name
        self.use_sail_chars = use_sail_chars
        self.show_wholine = show_wholine
        self.autocomplete = autocomplete
        self._isatty = self._detect_tty()
        self.install_autocomplete_signals()

    def install_autocomplete_signals(self) -> None:
        """Install SIGUSR1/SIGUSR2 handlers to toggle Tab autocomplete live."""
        if (
            hasattr(signal, "SIGUSR1")
            and hasattr(signal, "SIGUSR2")
            and threading.current_thread() is threading.main_thread()
        ):
            def _enable(_signum: int, _frame: object) -> None:
                self.autocomplete = True

            def _disable(_signum: int, _frame: object) -> None:
                self.autocomplete = False

            signal.signal(signal.SIGUSR1, _enable)
            signal.signal(signal.SIGUSR2, _disable)

    def _detect_tty(self) -> bool:
        try:
            return bool(self.stdin.isatty() and self.stdout.isatty())
        except Exception:
            return False

    @property
    def is_interactive(self) -> bool:
        return self._isatty

    def _format_out(self, text: str) -> str:
        out = render_for_terminal(text, use_unicode=self.use_sail_chars)
        if self.tty_uppercase:
            out = out.upper()
        return out

    def write(self, text: str) -> None:
        out = self._format_out(text)
        if self.baud <= 0:
            self.stdout.write(out)
            self.stdout.flush()
            return

        # 10 bits/char (1 start + 8 data + 1 stop)
        delay = 10.0 / float(self.baud)
        for ch in out:
            self.stdout.write(ch)
            self.stdout.flush()
            if ch != "\r":
                time.sleep(delay)

    def writeline(self, text: str = "") -> None:
        self.write(text + "\n")

    def write_wholine(
        self,
        ppn: str,
        *,
        job_num: int = 14,
        prog: str = "MONITOR",
        load: float = 1.42,
        disk_ops: int = 0,
    ) -> None:
        if not self.show_wholine:
            return
        self.writeline(
            format_wholine(
                ppn=ppn,
                job_num=job_num,
                line=self.line_name,
                prog=prog,
                load=load,
                disk_ops=disk_ops,
            )
        )

    def readline(self, prompt: str = "", *, completer: Optional[Completer] = None) -> str:
        if prompt:
            self.write(prompt)
        try:
            if self._isatty and self.stdin is sys.stdin and termios is not None:
                return read_interactive_line(
                    self.stdin,
                    self.stdout,
                    uppercase=self.tty_uppercase,
                    redraw_prompt=self._format_out(prompt),
                    completer=completer,
                    autocomplete_enabled=lambda: self.autocomplete,
                )
            line = self.stdin.readline()
        except KeyboardInterrupt as exc:
            self.writeline("^C")
            raise WAITSInterrupt() from exc
        if line == "":
            raise EOFError()
        line = line.rstrip("\r\n")
        if self.tty_uppercase:
            line = line.upper()
        return line

    def read_password(self, prompt: str = "Password: ") -> str:
        """Read a password without echoing if possible, or read line in piped mode."""
        if not self._isatty:
            return self.readline(prompt)
        try:
            import getpass

            self.write(prompt)
            pw = getpass.getpass(prompt="")
            return pw.upper() if self.tty_uppercase else pw
        except Exception:
            return self.readline(prompt)

    def bell(self) -> None:
        if self._isatty or os.environ.get("WAITS_EMIT_BELL") == "1":
            self.stdout.write("\a")
            self.stdout.flush()

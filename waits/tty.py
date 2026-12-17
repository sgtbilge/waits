"""Terminal and display I/O emulation for Stanford WAITS.

Supports interactive POSIX TTYs, non-interactive/piped I/O (unit tests &
waits_app.py), optional uppercase-only TTY mode, optional baud pacing
(110/300/1200/9600), Unicode SAIL glyph vs ASCII rendering, and the WAITS
Data Disc / III status wholine.
"""

from __future__ import annotations

import os
import sys
import time
from typing import Optional, TextIO

from waits.sail_chars import render_for_terminal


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
    ) -> None:
        self.stdin: TextIO = stdin if stdin is not None else sys.stdin
        self.stdout: TextIO = stdout if stdout is not None else sys.stdout
        self.tty_uppercase = tty_uppercase
        self.baud = max(0, int(baud))
        self.line_name = line_name
        self.use_sail_chars = use_sail_chars
        self.show_wholine = show_wholine
        self._isatty = self._detect_tty()

    def _detect_tty(self) -> bool:
        try:
            return bool(self.stdin.isatty() and self.stdout.isatty())
        except Exception:
            return False

    @property
    def is_interactive(self) -> bool:
        return self._isatty

    def write(self, text: str) -> None:
        out = render_for_terminal(text, use_unicode=self.use_sail_chars)
        if self.tty_uppercase:
            out = out.upper()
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

    def readline(self, prompt: str = "") -> str:
        if prompt:
            self.write(prompt)
        try:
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

"""E — Stanford AI Lab Display-Oriented Page/Line Editor (AIM-205).

Represents files as form-feed (\\f) separated pages and provides an authentic
page/line cursor with interactive commands (P, L, I, A, D, F, S, N, B, G, M, W,
Q/EXIT/E, Q!, ?) mapped to SAIL's classic E editor workflow.
"""

from __future__ import annotations

import re
from typing import List, Tuple

from waits.fs import PPN, WAITSFileSystem, format_filename, parse_file_spec
from waits.tty import Terminal, WAITSInterrupt


class EEditor:
    """Interactive E editor session for a WAITS file."""

    def __init__(
        self,
        fs: WAITSFileSystem,
        term: Terminal,
        ppn: PPN,
        file_spec: str,
    ) -> None:
        self.fs = fs
        self.term = term
        self.current_ppn = ppn
        name, ext, target_ppn = parse_file_spec(file_spec, ppn, default_ext="TXT")
        self.name = name
        self.ext = ext
        self.ppn = target_ppn
        self.pages: List[List[str]] = [[]]
        self.page_idx = 0
        self.line_idx = 0
        self.dirty = False
        self._load()

    @property
    def display_spec(self) -> str:
        return format_filename(self.name, self.ext, self.ppn)

    def _load(self) -> None:
        wf = self.fs.read_file(self.name, self.ext, self.ppn)
        if wf is None:
            self.pages = [[]]
            self.term.writeline(f"[NEW FILE: {self.display_spec}]")
        else:
            raw_pages = wf.content.split("\f")
            self.pages = [
                p.splitlines() if p != "" else [] for p in raw_pages
            ] or [[]]
            self.term.writeline(
                f"[LOADED {self.display_spec} — {len(self.pages)} PAGE(S)]"
            )

    def _save(self) -> None:
        content = "\f".join("\n".join(page) for page in self.pages)
        if content and not content.endswith("\n"):
            content += "\n"
        self.fs.write_file(
            self.name,
            self.ext,
            self.ppn,
            content,
            e_formatted=True,
        )
        self.dirty = False
        self.term.writeline(f"WRITTEN: {self.display_spec}")

    def _status_bar(self) -> str:
        cur_page = self.pages[self.page_idx]
        total_lines = len(cur_page)
        mod_flag = "*" if self.dirty else ""
        return (
            f"PAGE {self.page_idx + 1} OF {len(self.pages)}  "
            f"LINE {min(self.line_idx + 1, max(1, total_lines))}/{total_lines}  "
            f"FILE: {self.display_spec}{mod_flag}"
        )

    def _print_page(self, start: int = 1, end: int | None = None) -> None:
        lines = self.pages[self.page_idx]
        self.term.writeline(self._status_bar())
        if not lines:
            self.term.writeline("  <EMPTY PAGE>")
            return
        s = max(1, start)
        e = len(lines) if end is None else min(len(lines), end)
        for idx in range(s, e + 1):
            marker = ">" if (idx - 1) == self.line_idx else " "
            self.term.writeline(f"{marker}{idx:4d}: {lines[idx - 1]}")

    def _insert_lines(self, before_line_1based: int) -> None:
        lines = self.pages[self.page_idx]
        pos = max(0, min(len(lines), before_line_1based - 1))
        self.term.writeline(
            f"Insert before line {pos + 1} (enter '.' alone or EOF to finish):"
        )
        inserted = 0
        while True:
            try:
                raw = self.term.readline(f"{pos + 1:4d}+ ")
            except (EOFError, WAITSInterrupt):
                break
            if raw == "." or raw == "\x05":
                break
            lines.insert(pos, raw)
            pos += 1
            inserted += 1
            self.dirty = True
        self.line_idx = max(0, pos - 1)
        self.term.writeline(f"[{inserted} line(s) inserted]")

    def _find_text(self, query: str) -> None:
        if not query:
            self.term.writeline("Usage: F <text>")
            return
        for p_offset in range(len(self.pages)):
            p = (self.page_idx + p_offset) % len(self.pages)
            lines = self.pages[p]
            start_l = (self.line_idx + 1) if p_offset == 0 else 0
            for idx in range(start_l, len(lines)):
                if query.lower() in lines[idx].lower():
                    self.page_idx = p
                    self.line_idx = idx
                    self.term.writeline(
                        f"FOUND ON PAGE {p + 1}, LINE {idx + 1}: {lines[idx]}"
                    )
                    return
        self.term.writeline(f"NOT FOUND: {query!r}")

    def _substitute(self, arg: str) -> None:
        m = re.match(r"^(?:(\d+)\s+)?/([^/]*)/([^/]*)/$", arg.strip())
        if not m:
            self.term.writeline("Usage: S [line] /old/new/")
            return
        line_num = int(m.group(1)) if m.group(1) else None
        old_s, new_s = m.group(2), m.group(3)
        lines = self.pages[self.page_idx]
        count = 0
        indices = (
            [line_num - 1]
            if line_num is not None and 1 <= line_num <= len(lines)
            else range(len(lines))
        )
        for idx in indices:
            if old_s in lines[idx]:
                lines[idx] = lines[idx].replace(old_s, new_s)
                count += 1
                self.dirty = True
                self.line_idx = idx
        self.term.writeline(f"[{count} line(s) updated]")

    def run(self) -> None:
        from waits.complete import make_editor_completer

        self._print_page()
        ed_completer = make_editor_completer()
        while True:
            try:
                raw = self.term.readline("E* ", completer=ed_completer).strip()
            except EOFError:
                if self.dirty:
                    self._save()
                break
            except WAITSInterrupt:
                self.term.writeline("[Type Q to save & exit, Q! to discard]")
                continue
            if not raw:
                continue

            parts = raw.split(None, 1)
            cmd = parts[0].upper()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd in ("Q", "EXIT", "E", "SAVE"):
                self._save()
                break
            if cmd == "Q!":
                self.term.writeline("[EXIT WITHOUT SAVING]")
                break
            if cmd == "W":
                self._save()
            elif cmd == "P":
                self._print_page()
            elif cmd == "L":
                nums = [int(x) for x in re.findall(r"\d+", arg)]
                if len(nums) >= 2:
                    self._print_page(nums[0], nums[1])
                elif len(nums) == 1:
                    self._print_page(nums[0], nums[0])
                else:
                    self._print_page()
            elif cmd == "I":
                pos = int(arg) if arg.isdigit() else (self.line_idx + 1)
                self._insert_lines(pos)
            elif cmd == "A":
                self._insert_lines(len(self.pages[self.page_idx]) + 1)
            elif cmd == "D":
                nums = [int(x) for x in re.findall(r"\d+", arg)]
                lines = self.pages[self.page_idx]
                if not nums:
                    if lines:
                        del lines[self.line_idx]
                        self.line_idx = min(self.line_idx, max(0, len(lines) - 1))
                        self.dirty = True
                        self.term.writeline("[1 line deleted]")
                else:
                    a = max(1, nums[0])
                    b = min(len(lines), nums[1] if len(nums) > 1 else a)
                    if a <= b <= len(lines):
                        del lines[a - 1 : b]
                        self.line_idx = min(a - 1, max(0, len(lines) - 1))
                        self.dirty = True
                        self.term.writeline(f"[{b - a + 1} line(s) deleted]")
                    else:
                        self.term.writeline("Line range out of bounds.")
            elif cmd == "F":
                self._find_text(arg)
            elif cmd == "S":
                self._substitute(arg)
            elif raw.startswith("/"):
                self._substitute(raw)
            elif cmd == "N":
                if self.page_idx + 1 < len(self.pages):
                    self.page_idx += 1
                    self.line_idx = 0
                else:
                    self.term.writeline("[AT LAST PAGE]")
                self._print_page()
            elif cmd == "B":
                if self.page_idx > 0:
                    self.page_idx -= 1
                    self.line_idx = 0
                else:
                    self.term.writeline("[AT FIRST PAGE]")
                self._print_page()
            elif cmd == "G":
                if arg.isdigit():
                    target = int(arg) - 1
                    if 0 <= target < len(self.pages):
                        self.page_idx = target
                        self.line_idx = 0
                        self._print_page()
                    else:
                        self.term.writeline(f"Page must be 1..{len(self.pages)}")
                else:
                    self.term.writeline("Usage: G <page_number>")
            elif cmd == "M":
                lines = self.pages[self.page_idx]
                split_at = min(len(lines), self.line_idx + 1)
                head = lines[:split_at]
                tail = lines[split_at:]
                self.pages[self.page_idx] = head
                self.pages.insert(self.page_idx + 1, tail)
                self.page_idx += 1
                self.line_idx = 0
                self.dirty = True
                self.term.writeline(
                    f"[PAGE MARK INSERTED — NOW ON PAGE {self.page_idx + 1}]"
                )
            elif cmd in ("?", "H", "HELP"):
                self.term.writeline(
                    "E COMMANDS: P(rint) L(ist a b) I(nsert n) A(ppend) D(elete a b)\n"
                    "  F <txt>  S /old/new/  N(ext page)  B(ack page)  G <page>  M(ark page)\n"
                    "  W(rite)  Q/EXIT/E (save & quit)  Q! (discard & quit)\n"
                    "  [SAIL bucky-bit equivalents: αP αD αF αN αB εE]"
                )
            else:
                self.term.writeline(f"Unknown E command: {raw!r} (type ? for help)")

"""WAITS 9.18 Monitor Executive (SU-AI KL10 / Stanford AI Lab).

Provides the authentic `.` monitor prompt, `[PRJ,PRG]` login/alias/kjob,
live WHO/FINGER/SYSTAT/WHOLINE, file operations, SAIL/LISP/PUB/E/CCRMA/BALLOTS
subsystems, Prancing Pony (PONY) vending ledger, MAIL/SEND/NEWS/FORTUNE,
and .DO command script execution.
"""

from __future__ import annotations

import datetime
import random
import re
from typing import Dict, List, Optional, Tuple

from waits.ballots import BallotsSession
from waits.ccrma import (
    run_conductor_session,
    run_sambox_session,
    run_score_session,
)
from waits.complete import make_login_ppn_completer, make_monitor_completer
from waits.demos import run_advent, run_life, run_parry, run_spacewar
from waits.editor import EEditor
from waits.fs import PPN, WAITSFileSystem, format_filename, parse_file_spec
from waits.help_docs import FORTUNES, NEWS_ITEMS, get_help_text, get_memo_text
from waits.library import seed_default_library
from waits.lisp16 import run_lisp_file, run_lisp_repl
from waits.pub import run_pub_command
from waits.sail_chars import format_sail_table
from waits.sail_lang import run_sail_file, run_sail_repl
from waits.tty import Terminal, WAITSInterrupt


SIMULATED_ONLINE_JOBS: List[Tuple[int, str, str, str, str]] = [
    (2, "[1,JMC]", "DD03", "LISP", "0:42"),
    (5, "[MUS,JC]", "DD11", "SCORE", "1:18"),
    (7, "[MUS,LCS]", "DD14", "MUS10", "0:31"),
    (9, "[1,DEK]", "III1", "TEX", "2:05"),
    (11, "[1,LES]", "DD02", "PONY", "0:09"),
    (16, "[1,DON]", "DD19", "ADVENT", "0:54"),
    (19, "[MUS,BIL]", "IMP0", "SAMBOX", "0:27"),
]

PONY_MENU: Dict[str, Tuple[str, float]] = {
    "YOGURT": ("Peach Yogurt", 0.35),
    "COKE": ("Coca-Cola", 0.25),
    "TAB": ("Tab Diet Cola", 0.15),
    "COOKIE": ("Chocolate Chip Cookie", 0.20),
    "COFFEE": ("Coffee (Black)", 0.10),
    "APPLE": ("Red Apple", 0.15),
    "BAGEL": ("Sesame Bagel", 0.30),
}


class WAITSMonitor:
    """Stanford AI Lab WAITS 9.18 KL10 Monitor."""

    def __init__(
        self,
        fs: Optional[WAITSFileSystem] = None,
        term: Optional[Terminal] = None,
        *,
        live_catalog: bool = False,
    ) -> None:
        self.fs = fs or WAITSFileSystem()
        seed_default_library(self.fs)
        self.term = term or Terminal()
        self.live_catalog = live_catalog

        self.logged_in = False
        self.login_ppn = PPN("1", "STU")
        self.alias_ppn = PPN("1", "STU")
        self.job_num = 14
        self.current_prog = "MONITOR"

    @property
    def active_ppn(self) -> PPN:
        return self.alias_ppn

    def _banner(self) -> None:
        now = datetime.datetime.now().strftime("%d-%b-%y %H:%M")
        self.term.writeline(
            "STANFORD ARTIFICIAL INTELLIGENCE LABORATORY — WAITS 9.18 / KL10 (SU-AI)\n"
            f"LINE {self.term.line_name}   {now}   LOAD 1.42\n"
            "Type `L [1,STU]` to log in (or LOGIN [PRJ,PRG]), `HELP` for commands."
        )

    def _do_login(self, arg: str = "") -> None:
        raw = arg.strip()
        if not raw:
            try:
                raw = self.term.readline(
                    "PPN [1,STU]: ",
                    completer=make_login_ppn_completer(self.fs),
                ).strip()
            except EOFError:
                return
        if not raw:
            raw = "[1,STU]"
        try:
            ppn = PPN.parse(raw, default=PPN("1", "STU"))
        except ValueError as exc:
            self.term.writeline(f"?{exc}")
            return

        self.login_ppn = ppn
        self.alias_ppn = ppn
        self.logged_in = True
        self.fs.touch_login(ppn)
        acc = self.fs.get_account(ppn)
        name = acc.full_name if acc else f"SAIL User {ppn.prg}"
        unread = len(self.fs.get_mail(ppn.prg, unread_only=True))
        now = datetime.datetime.now().strftime("%a %d-%b-%y %H:%M")
        self.term.writeline(f"JOB {self.job_num}  SU-AI WAITS 9.18  {now}  {ppn} ({name})")
        if unread:
            self.term.writeline(f"You have {unread} unread MAIL message(s). Type `MAIL` to read.")
        self.term.writeline("Try `WHO`, `DIR`, `SCORE FMBELL`, `CONDUCTOR`, `LISP`, `SAIL`, `BALLOTS`, or `HELP`.")

    def _cmd_who(self, filter_arg: str = "") -> None:
        flt = filter_arg.strip().upper()
        self.term.writeline("JOB  PPN        LINE  PROG     TIME   NAME")
        self.term.writeline("---  ---------  ----  -------  -----  ---------------------------")
        jobs = list(SIMULATED_ONLINE_JOBS)
        if self.logged_in:
            jobs.append((self.job_num, str(self.login_ppn), self.term.line_name, self.current_prog, "0:03"))
        for job_no, ppn_s, line_s, prog_s, runtime in sorted(jobs, key=lambda x: x[0]):
            acc = self.fs.get_account(ppn_s)
            full_name = acc.full_name if acc else "SAIL User"
            if flt and flt not in ppn_s and flt not in full_name.upper() and flt not in prog_s:
                continue
            self.term.writeline(
                f"{job_no:3d}  {ppn_s:<9}  {line_s:<4}  {prog_s:<7}  {runtime:>5}  {full_name}"
            )

    def _cmd_finger(self, target: str = "") -> None:
        q = target.strip().upper()
        if not q:
            self._cmd_who()
            return
        matches = []
        if "[" in q or "," in q:
            try:
                acc = self.fs.get_account(PPN.parse(q))
                if acc:
                    matches = [acc]
            except ValueError:
                pass
        if not matches:
            matches = self.fs.find_accounts_by_prg(q)
        if not matches:
            self.term.writeline(f"No SAIL user matching {target!r}.")
            return
        for acc in matches:
            self.term.writeline(
                f"User: {acc.full_name}  {acc.ppn}\n"
                f"  Office  : {acc.office}\n"
                f"  Project : {acc.project_note}\n"
                f"  PONY Tab: ${acc.pony_tab:.2f}   Last login: {acc.last_login or 'active now'}"
            )

    def _cmd_dir(self, arg: str = "") -> None:
        spec = arg.strip()
        if not spec:
            name_pat, ext_pat, target_ppn = "*", "*", self.active_ppn
        elif spec.startswith("[") and spec.endswith("]"):
            name_pat, ext_pat, target_ppn = "*", "*", PPN.parse(spec, self.active_ppn)
        else:
            name_pat, ext_pat, target_ppn = parse_file_spec(spec, self.active_ppn, default_ext="*")
            if not ext_pat:
                ext_pat = "*"

        files = self.fs.list_files(target_ppn, name_pat, ext_pat)
        if not files:
            self.term.writeline(f"%NO FILES MATCHING {name_pat}.{ext_pat}{target_ppn}")
            return
        total_words = 0
        self.term.writeline(f"DIRECTORY {target_ppn}")
        for wf in files:
            total_words += wf.word_count
            self.term.writeline(
                f"  {wf.name:<6} {wf.ext:<3}  {wf.word_count:5d}w  <{wf.protection}>  {wf.modified}  {wf.ppn}"
            )
        self.term.writeline(f"TOTAL: {len(files)} FILE(S), {total_words} PDP-10 WORDS")

    def _cmd_type(self, arg: str) -> None:
        if not arg:
            self.term.writeline("Usage: TYPE <file.ext[PRJ,PRG]>")
            return
        wf = self.fs.resolve_file(
            arg,
            self.active_ppn,
            fallback_ppns=(PPN("1", "JMC"), PPN("MUS", "JC"), PPN("DOC", "MUS"), PPN("AIM", "DOC"), PPN("1", "3")),
        )
        if wf is None:
            self.term.writeline(f"?FILE NOT FOUND: {arg}")
            return
        self.term.writeline(wf.content.replace("\f", "\n--- [PAGE BREAK] ---\n").rstrip("\n"))

    def _cmd_copy_or_rename(self, cmd: str, arg: str) -> None:
        # Accepts DST=SRC or SRC DST
        if "=" in arg:
            dst_s, src_s = [x.strip() for x in arg.split("=", 1)]
        else:
            parts = arg.split()
            if len(parts) != 2:
                self.term.writeline(f"Usage: {cmd} <dst>=<src>  or  {cmd} <src> <dst>")
                return
            src_s, dst_s = parts[0], parts[1]

        s_name, s_ext, s_ppn = parse_file_spec(src_s, self.active_ppn)
        d_name, d_ext, d_ppn = parse_file_spec(dst_s, self.active_ppn, default_ext=s_ext)
        if cmd == "COPY":
            res = self.fs.copy_file(s_name, s_ext, s_ppn, d_name, d_ext, d_ppn)
            if res is None:
                self.term.writeline(f"?SOURCE NOT FOUND: {src_s}")
            else:
                self.term.writeline(f"COPIED -> {res.full_name}{res.ppn}")
        else:
            ok = self.fs.rename_file(s_name, s_ext, s_ppn, d_name, d_ext, d_ppn)
            if not ok:
                self.term.writeline(f"?SOURCE NOT FOUND: {src_s}")
            else:
                self.term.writeline(f"RENAMED -> {format_filename(d_name, d_ext, d_ppn)}")

    def _cmd_create(self, arg: str) -> None:
        if not arg:
            self.term.writeline("Usage: CREATE <file.ext>")
            return
        name, ext, ppn = parse_file_spec(arg, self.active_ppn, default_ext="TXT")
        self.term.writeline(f"Creating {format_filename(name, ext, ppn)} (end with '.' on its own line):")
        lines: List[str] = []
        while True:
            try:
                ln = self.term.readline("")
            except (EOFError, WAITSInterrupt):
                break
            if ln == ".":
                break
            lines.append(ln)
        wf = self.fs.write_file(name, ext, ppn, "\n".join(lines) + "\n")
        self.term.writeline(f"SAVED {wf.full_name}{wf.ppn}")

    def _cmd_mail(self) -> None:
        msgs = self.fs.get_mail(self.login_ppn.prg)
        if not msgs:
            self.term.writeline(f"No mail for [{self.login_ppn.prj},{self.login_ppn.prg}].")
            return
        for idx, m in enumerate(msgs, start=1):
            flag = "NEW" if not m.read else "READ"
            self.term.writeline(
                f"--- Message {idx} [{flag}] from {m.sender_ppn} ({m.timestamp}) ---\n"
                f"Subject: {m.subject}\n{m.body}"
            )
        self.fs.mark_all_read(self.login_ppn.prg)

    def _cmd_send(self, arg: str) -> None:
        if not arg:
            self.term.writeline("Usage: SEND <prg> [message...]")
            return
        parts = arg.split(None, 1)
        rcpt = parts[0].strip().strip("[]").split(",")[-1].upper()[:3]
        if len(parts) > 1:
            subj = "(SAIL message)"
            body = parts[1]
        else:
            try:
                subj = self.term.readline("Subject: ").strip() or "(SAIL message)"
                self.term.writeline("Message (end with '.' on its own line):")
                lines: List[str] = []
                while True:
                    ln = self.term.readline("")
                    if ln == ".":
                        break
                    lines.append(ln)
                body = "\n".join(lines)
            except (EOFError, WAITSInterrupt):
                return
        self.fs.send_mail(self.login_ppn, rcpt, subj, body)
        self.term.writeline(f"MAIL QUEUED FOR {rcpt}.")
        if rcpt == "JC" and "FM" in (subj + body).upper():
            self.fs.send_mail(
                PPN("MUS", "JC"),
                self.login_ppn.prg,
                "Re: FM synthesis",
                "Try c:m = 1:1.414 with peak modulation index I=8 in `SCORE FMBELL`!",
            )

    def _cmd_pony(self, arg: str) -> None:
        parts = arg.split()
        tab = self.fs.get_pony_tab(self.login_ppn)
        if not parts:
            self.term.writeline(f"PRANCING PONY VENDING LEDGER — {self.login_ppn} TAB: ${tab:.2f}")
            for k, (desc, price) in PONY_MENU.items():
                self.term.writeline(f"  {k:<8} ${price:.2f}  {desc}")
            self.term.writeline("Use: PONY BUY <item>  or  PONY PAY [amount]")
            return
        sub = parts[0].upper()
        if sub == "BUY" and len(parts) >= 2:
            item = parts[1].upper()
            if item not in PONY_MENU:
                self.term.writeline(f"Not in Prancing Pony: {item}. Try: {', '.join(PONY_MENU)}")
                return
            desc, price = PONY_MENU[item]
            new_tab = self.fs.charge_pony(self.login_ppn, price)
            self.term.writeline(f"*CLUNK* Dispensed {desc} (${price:.2f}). New tab: ${new_tab:.2f}")
        elif sub == "PAY":
            amt = float(parts[1]) if len(parts) >= 2 else None
            new_tab = self.fs.pay_pony(self.login_ppn, amt)
            self.term.writeline(f"PONY tab settled. Remaining balance: ${new_tab:.2f}")
        else:
            self.term.writeline("Usage: PONY | PONY BUY <item> | PONY PAY [amount]")

    def _cmd_do(self, arg: str) -> None:
        if not arg:
            self.term.writeline("Usage: DO <script.do>")
            return
        wf = self.fs.resolve_file(arg, self.active_ppn, search_exts=("DO", ""))
        if wf is None:
            self.term.writeline(f"?DO FILE NOT FOUND: {arg}")
            return
        for raw in wf.content.splitlines():
            cmd = raw.strip()
            if not cmd or cmd.startswith(";"):
                continue
            self.term.writeline(f".{cmd}")
            self.execute_command(cmd)

    def _run_program(self, prog: str, arg: str = "") -> bool:
        """Dispatch a WAITS program or subsystem. Returns False if user logged off."""
        p = prog.upper()
        self.current_prog = p
        try:
            if p in ("E", "ET", "EDIT", "TECO"):
                if not arg:
                    self.term.writeline("Usage: E <file.ext>")
                else:
                    EEditor(self.fs, self.term, self.active_ppn, arg).run()
            elif p in ("LISP", "LSP"):
                if arg:
                    run_lisp_file(self.fs, self.term, self.active_ppn, arg)
                else:
                    run_lisp_repl(self.fs, self.term, self.active_ppn)
            elif p in ("SAIL", "EXECUTE", "COMPILE"):
                if arg:
                    run_sail_file(self.fs, self.term, self.active_ppn, arg)
                else:
                    run_sail_repl(self.fs, self.term, self.active_ppn)
            elif p == "PUB":
                run_pub_command(self.fs, self.term, self.active_ppn, arg.split())
            elif p in ("SCORE", "MUS10", "MUSIC", "MUSICV"):
                run_score_session(self.fs, self.term, self.active_ppn, initial_target=arg or None)
            elif p == "SAMBOX":
                run_sambox_session(self.fs, self.term, self.active_ppn)
            elif p in ("CONDUCTOR", "BATON"):
                run_conductor_session(self.fs, self.term, self.active_ppn, initial_target=arg or None)
            elif p in ("BALLOTS", "LIBRARY", "RLIN"):
                BallotsSession(self.term, live=self.live_catalog).run()
            elif p == "TELNET":
                if not arg or arg.upper() in ("BALLOTS", "360", "CIT", "LIBRARY"):
                    BallotsSession(self.term, live=self.live_catalog).run()
                else:
                    self.term.writeline(f"HOST {arg.upper()} NOT REACHABLE OVER IMP; TRY `TELNET BALLOTS`.")
            elif p == "PARRY":
                run_parry(self.term)
            elif p in ("ADVENT", "ADVENTURE"):
                run_advent(self.term)
            elif p in ("SPACEW", "SPACEWAR"):
                run_spacewar(self.term)
            elif p == "LIFE":
                run_life(self.term)
            else:
                # Check if user typed a filename matching a .LSP/.SAI/.SCR/.PUB/.DO file
                wf = self.fs.resolve_file(arg or p, self.active_ppn)
                if wf is not None and wf.ext == "LSP":
                    run_lisp_file(self.fs, self.term, self.active_ppn, wf.full_name + wf.ppn)
                elif wf is not None and wf.ext == "SAI":
                    run_sail_file(self.fs, self.term, self.active_ppn, wf.full_name + wf.ppn)
                else:
                    self.term.writeline(f"?NO SUCH PROGRAM OR COMMAND: {prog} (type HELP)")
        finally:
            self.current_prog = "MONITOR"
        return True

    def execute_command(self, line: str) -> bool:
        """Execute a single monitor command line. Returns False to terminate session."""
        raw = line.strip()
        if not raw:
            return True

        parts = raw.split(None, 1)
        cmd = parts[0].upper()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd in ("KJOB", "K", "LOGOUT", "BYE", "EXIT", "QUIT"):
            now = datetime.datetime.now().strftime("%H:%M")
            self.term.writeline(
                f"JOB {self.job_num}  {self.login_ppn}  LOGGED OFF SU-AI AT {now}  KJOB"
            )
            return False

        if cmd in ("L", "LOGIN"):
            self._do_login(arg)
            return True

        if not self.logged_in and cmd not in ("HELP", "?", "WHO", "W", "FINGER", "F", "SYSTAT", "DAYTIME", "TIME", "SAILCHARS", "FORTUNE", "NEWS"):
            self.term.writeline("Please log in first (`L [1,STU]`).")
            return True

        if cmd == "ALIAS":
            if not arg:
                self.term.writeline(f"ALIAS IS {self.alias_ppn}")
            else:
                try:
                    self.alias_ppn = PPN.parse(arg, default=self.login_ppn)
                    self.term.writeline(f"ALIAS -> {self.alias_ppn}")
                except ValueError as exc:
                    self.term.writeline(f"?{exc}")
        elif cmd in ("WHO", "W"):
            self._cmd_who(arg)
        elif cmd in ("FINGER", "F"):
            self._cmd_finger(arg)
        elif cmd == "SYSTAT":
            self.term.writeline(
                f"SU-AI WAITS 9.18  KL10 #1026  UP 14d 06:22  LOAD 1.42  "
                f"JOBS: {len(SIMULATED_ONLINE_JOBS) + (1 if self.logged_in else 0)}  "
                f"DISK OPS: {self.fs.disk_ops}"
            )
        elif cmd in ("DAYTIME", "TIME"):
            self.term.writeline(datetime.datetime.now().strftime("%A, %d-%b-%Y %H:%M:%S PST"))
        elif cmd == "WHOLINE":
            if arg.upper() in ("OFF", "0"):
                self.term.show_wholine = False
                self.term.writeline("WHOLINE OFF")
            else:
                self.term.show_wholine = True
                self.term.writeline("WHOLINE ON")
        elif cmd == "SAILCHARS":
            self.term.writeline(format_sail_table())
        elif cmd in ("HELP", "?"):
            self.term.writeline(get_help_text(arg))
        elif cmd == "READ":
            self.term.writeline(get_memo_text(arg))
        elif cmd == "NEWS":
            self.term.writeline("SAIL / CCRMA / ARPANET NEWS:\n" + "\n\n".join(NEWS_ITEMS))
        elif cmd == "FORTUNE":
            self.term.writeline(random.choice(FORTUNES))
        elif cmd in ("DIR", "FILES"):
            self._cmd_dir(arg)
        elif cmd in ("TYPE", "LIST"):
            self._cmd_type(arg)
        elif cmd in ("COPY", "RENAME"):
            self._cmd_copy_or_rename(cmd, arg)
        elif cmd in ("DELETE", "DEL"):
            if not arg:
                self.term.writeline("Usage: DELETE <file.ext>")
            else:
                name, ext, target_ppn = parse_file_spec(arg, self.active_ppn)
                if self.fs.delete_file(name, ext, target_ppn):
                    self.term.writeline(f"DELETED {format_filename(name, ext, target_ppn)}")
                else:
                    self.term.writeline(f"?FILE NOT FOUND: {arg}")
        elif cmd == "PROTECT":
            p_args = arg.split()
            if len(p_args) != 2:
                self.term.writeline("Usage: PROTECT <file> <octal_3digit>")
            else:
                name, ext, target_ppn = parse_file_spec(p_args[0], self.active_ppn)
                try:
                    if self.fs.set_protection(name, ext, target_ppn, p_args[1]):
                        self.term.writeline(f"PROTECTED {format_filename(name, ext, target_ppn)} <{p_args[1]}>")
                    else:
                        self.term.writeline(f"?FILE NOT FOUND: {p_args[0]}")
                except ValueError as exc:
                    self.term.writeline(f"?{exc}")
        elif cmd == "CREATE":
            self._cmd_create(arg)
        elif cmd in ("SPOOL", "XSPOOL"):
            if not arg:
                self.term.writeline("Usage: SPOOL <file>")
            else:
                self.term.writeline(f"[SPOOLED {arg.upper()} TO XGP/LPT QUEUE]")
        elif cmd == "DO":
            self._cmd_do(arg)
        elif cmd in ("MAIL", "RCV"):
            self._cmd_mail()
        elif cmd == "SEND":
            self._cmd_send(arg)
        elif cmd == "PONY":
            self._cmd_pony(arg)
        elif cmd == "SET":
            s_parts = arg.split()
            if len(s_parts) >= 2 and s_parts[0].upper() == "BAUD" and s_parts[1].isdigit():
                self.term.baud = int(s_parts[1])
                self.term.writeline(f"BAUD = {self.term.baud}")
            elif len(s_parts) >= 2 and s_parts[0].upper() == "WHOLINE":
                self.term.show_wholine = s_parts[1].upper() == "ON"
                self.term.writeline(f"WHOLINE = {'ON' if self.term.show_wholine else 'OFF'}")
            elif len(s_parts) >= 2 and s_parts[0].upper() == "SAILCHARS":
                self.term.use_sail_chars = s_parts[1].upper() == "ON"
                self.term.writeline(f"SAILCHARS = {'ON' if self.term.use_sail_chars else 'OFF'}")
            else:
                self.term.writeline("Usage: SET BAUD <n> | SET WHOLINE ON|OFF | SET SAILCHARS ON|OFF")
        elif cmd in ("R", "RUN"):
            if not arg:
                self.term.writeline("Usage: R <program> [args]")
            else:
                sub_parts = arg.split(None, 1)
                return self._run_program(sub_parts[0], sub_parts[1] if len(sub_parts) > 1 else "")
        else:
            return self._run_program(cmd, arg)

        return True

    def run_session(self, auto_ppn: Optional[str] = None) -> None:
        self._banner()
        if auto_ppn:
            self._do_login(auto_ppn)

        monitor_completer = make_monitor_completer(self)
        while True:
            if self.logged_in:
                self.term.write_wholine(
                    str(self.active_ppn),
                    job_num=self.job_num,
                    prog=self.current_prog,
                    disk_ops=self.fs.disk_ops,
                )
            try:
                line = self.term.readline(".", completer=monitor_completer)
            except EOFError:
                self.term.writeline("")
                break
            except WAITSInterrupt:
                self.term.writeline("^C")
                continue

            if not self.execute_command(line):
                break

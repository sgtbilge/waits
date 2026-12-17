"""Context-aware Tab completion helpers for WAITS Monitor & subsystems."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Callable, Iterable, List, Optional, Sequence, Tuple

from waits.tty import Completer, CompletionResult

if TYPE_CHECKING:
    from waits.fs import PPN, WAITSFileSystem
    from waits.lisp16 import Lisp16
    from waits.monitor import WAITSMonitor


MONITOR_COMMANDS = [
    "ADVENT",
    "ADVENTURE",
    "ALIAS",
    "BALLOTS",
    "BATON",
    "BYE",
    "COMPILE",
    "CONDUCTOR",
    "COPY",
    "CREATE",
    "DAYTIME",
    "DEL",
    "DELETE",
    "DIR",
    "DO",
    "E",
    "EDIT",
    "ET",
    "EXECUTE",
    "EXIT",
    "FILES",
    "FINGER",
    "FORTUNE",
    "HELP",
    "KJOB",
    "LIBRARY",
    "LIFE",
    "LISP",
    "LIST",
    "LOGIN",
    "LOGOUT",
    "MAIL",
    "MUS10",
    "MUSIC",
    "NEWS",
    "PARRY",
    "PONY",
    "PROTECT",
    "PUB",
    "QUIT",
    "R",
    "RCV",
    "READ",
    "RENAME",
    "RLIN",
    "RUN",
    "SAIL",
    "SAILCHARS",
    "SAMBOX",
    "SCORE",
    "SEND",
    "SET",
    "SPACEWAR",
    "SPOOL",
    "SYSTAT",
    "TECO",
    "TELNET",
    "TIME",
    "TYPE",
    "WHO",
    "WHOLINE",
    "XSPOOL",
]

MONITOR_NO_ARG_COMMANDS = frozenset({
    "ADVENT",
    "ADVENTURE",
    "BALLOTS",
    "BYE",
    "DAYTIME",
    "EXIT",
    "FORTUNE",
    "KJOB",
    "LIBRARY",
    "LIFE",
    "LOGOUT",
    "MAIL",
    "NEWS",
    "PARRY",
    "QUIT",
    "RCV",
    "RLIN",
    "SAILCHARS",
    "SAMBOX",
    "SPACEWAR",
    "SYSTAT",
    "TIME",
})

RUNNABLE_PROGRAMS = [
    "ADVENT",
    "BALLOTS",
    "CONDUCTOR",
    "E",
    "LIFE",
    "LISP",
    "MUS10",
    "PARRY",
    "PUB",
    "SAIL",
    "SAMBOX",
    "SCORE",
    "SPACEWAR",
    "TECO",
    "TELNET",
]

EDITOR_COMMANDS = [
    "A",
    "B",
    "D",
    "E",
    "EXIT",
    "F",
    "G",
    "H",
    "HELP",
    "I",
    "L",
    "M",
    "N",
    "P",
    "Q",
    "Q!",
    "S",
    "SAVE",
    "W",
]

BALLOTS_COMMANDS = [
    "BYE",
    "DIS",
    "DISPLAY",
    "EXIT",
    "FIN",
    "FIND",
    "HELP",
    "LIVE",
    "LOGOFF",
    "QUIT",
    "SET",
    "SHOW",
]

SCORE_COMMANDS = [
    "BYE",
    "CLEAR",
    "COMPILE",
    "EXIT",
    "HELP",
    "INS",
    "LIST",
    "LOAD",
    "NOTE",
    "PATCH",
    "PLAY",
    "QUIT",
    "RENDER",
    "SAVE",
    "SET",
    "SPATIAL",
    "SPECTRUM",
    "WAVE",
]

SCORE_SET_PARAMS = [
    "ATTACK",
    "CARRIER",
    "DECAY",
    "INDEX",
    "MOD",
    "PEAK",
    "REVERB",
    "TEMPO",
]

SAMBOX_COMMANDS = [
    "ALLOC",
    "BYE",
    "DAC",
    "EXIT",
    "HELP",
    "LOAD",
    "PATCH",
    "PLAY",
    "QUIT",
    "RENDER",
    "STATUS",
]

CONDUCTOR_COMMANDS = [
    "BATON",
    "BRIGHT",
    "BYE",
    "DYN",
    "EXIT",
    "HELP",
    "LOAD",
    "PERFORM",
    "PLAY",
    "QUIT",
    "RENDER",
    "RUBATO",
    "SHOW",
    "TEMPO",
]

LIFE_COMMANDS = ["CLEAR", "LOAD", "QUIT", "STEP"]
SPACEWAR_COMMANDS = ["BYE", "F", "H", "L", "Q", "QUIT", "R", "S", "T"]

ADVENT_COMMANDS = [
    "D",
    "DROP",
    "E",
    "GET",
    "GO",
    "I",
    "IN",
    "INVENTORY",
    "L",
    "LIGHT",
    "LOOK",
    "N",
    "ON",
    "OUT",
    "PLUGH",
    "QUIT",
    "S",
    "SCORE",
    "TAKE",
    "U",
    "UNLOCK",
    "W",
    "XYZZY",
]

LISP_SPECIAL_FORMS = [
    "AND",
    "BYE",
    "COND",
    "DEFUN",
    "DSKIN",
    "EXIT",
    "LAMBDA",
    "LET",
    "OR",
    "PROGN",
    "QUIT",
    "QUOTE",
    "SETQ",
]

SAIL_KEYWORDS = [
    "BEGIN",
    "BYE",
    "COMMENT",
    "END;",
    "EXIT",
    "FOREACH",
    "INTEGER",
    "ITEM",
    "MAKE",
    "PRINT",
    "QUIT",
    "REAL",
    "STRING",
]


def prefix_matches(prefix: str, candidates: Iterable[str]) -> List[str]:
    """Return sorted unique candidates matching prefix case-insensitively."""
    up = prefix.upper()
    seen = set()
    out: List[str] = []
    for cand in candidates:
        if cand in seen:
            continue
        if cand.upper().startswith(up):
            seen.add(cand)
            out.append(cand)
    return sorted(out, key=str.upper)


def _tokenize_with_offsets(text: str) -> Tuple[List[Tuple[str, int, int]], bool]:
    """Return ([(token, start, end), ...], trailing_space)."""
    tokens = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    trailing_space = bool(text) and text[-1].isspace()
    return tokens, trailing_space


def list_all_ppns(fs: "WAITSFileSystem") -> List[str]:
    """Return all known [PRJ,PRG] directory strings sorted cleanly."""
    from waits.monitor import SIMULATED_ONLINE_JOBS

    ppns = set(fs.accounts.keys()) | set(fs.files.keys())
    for _, ppn_s, _, _, _ in SIMULATED_ONLINE_JOBS:
        ppns.add(ppn_s)
    return sorted(ppns)


def list_all_prg_ids(fs: "WAITSFileSystem") -> List[str]:
    """Return known programmer initials (PRG) and PPNs."""
    prgs = set()
    for ppn_s in list_all_ppns(fs):
        inner = ppn_s.strip("[]")
        if "," in inner:
            prgs.add(inner.split(",", 1)[1].strip())
    return sorted(prgs | set(list_all_ppns(fs)))


def complete_waits_ppn(
    fs: "WAITSFileSystem",
    prefix: str,
    replace_start: int,
) -> Optional[CompletionResult]:
    """Complete a WAITS [PRJ,PRG] PPN with or without a leading '['."""
    all_ppns = list_all_ppns(fs)
    up = prefix.strip().upper()
    if not up:
        return CompletionResult(replace_start=replace_start, matches=all_ppns, append_space=False)

    matches = [p for p in all_ppns if p.upper().startswith(up)]
    if not matches and not up.startswith("["):
        matches = [p for p in all_ppns if p.strip("[]").upper().startswith(up)]
    if not matches:
        return None
    return CompletionResult(replace_start=replace_start, matches=matches, append_space=False)


def complete_waits_filespec(
    fs: "WAITSFileSystem",
    active_ppn: "PPN",
    prefix: str,
    replace_start: int,
    *,
    preferred_exts: Optional[Sequence[str]] = None,
) -> Optional[CompletionResult]:
    """Complete WAITS filespecs (NAME.EXT or NAME.EXT[PRJ,PRG]) and [PRJ,PRG]."""
    up = prefix.upper()
    if up.startswith("["):
        return complete_waits_ppn(fs, prefix, replace_start)

    active_key = str(active_ppn)
    active_files: List[str] = []
    other_files: List[str] = []
    pref_set = {e.upper() for e in preferred_exts} if preferred_exts else None

    for ppn_key, dir_map in sorted(fs.files.items()):
        for wf in dir_map.values():
            if ppn_key == active_key:
                active_files.append(wf.full_name)
            else:
                other_files.append(f"{wf.full_name}{ppn_key}")

    all_specs = sorted(set(active_files + other_files), key=str.upper)
    if not up:
        if pref_set:
            pref_active = [s for s in sorted(set(active_files), key=str.upper) if _spec_ext(s) in pref_set]
            if pref_active:
                return CompletionResult(replace_start=replace_start, matches=pref_active, append_space=False)
            pref_all = [s for s in all_specs if _spec_ext(s) in pref_set]
            if pref_all:
                return CompletionResult(replace_start=replace_start, matches=pref_all, append_space=False)
        local_sorted = sorted(set(active_files), key=str.upper)
        return CompletionResult(
            replace_start=replace_start,
            matches=local_sorted if local_sorted else all_specs,
            append_space=False,
        )

    matches = prefix_matches(up, all_specs)
    if pref_set:
        pref_matches = [m for m in matches if _spec_ext(m) in pref_set]
        if pref_matches:
            matches = pref_matches
    if not matches:
        return None
    return CompletionResult(replace_start=replace_start, matches=matches, append_space=False)


def _spec_ext(spec: str) -> str:
    head = spec.split("[", 1)[0]
    if "." in head:
        return head.rsplit(".", 1)[1].upper()
    return ""


def make_login_ppn_completer(fs: "WAITSFileSystem") -> Completer:
    """Complete known [PRJ,PRG] PPNs at login prompt."""
    def completer(line: str) -> Optional[CompletionResult]:
        stripped = line.lstrip()
        lead = len(line) - len(stripped)
        return complete_waits_ppn(fs, stripped, lead)

    return completer


def make_monitor_completer(monitor: "WAITSMonitor") -> Completer:
    """Create a context-aware Tab completer for the WAITS `.` monitor prompt."""
    from waits.ccrma import BUILTIN_STUDIES
    from waits.help_docs import HELP_TOPICS, MEMOS
    from waits.monitor import PONY_MENU

    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(
                replace_start=len(line),
                matches=MONITOR_COMMANDS,
                append_space=False,
            )

        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, MONITOR_COMMANDS)
            if not matches:
                return None
            append_space = len(matches) == 1 and matches[0] not in MONITOR_NO_ARG_COMMANDS
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=append_space,
            )

        cmd = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]

        if cmd == "CREATE":
            return None

        if cmd in ("R", "RUN"):
            if arg_tokens:
                return None
            matches = prefix_matches(cur_tok, RUNNABLE_PROGRAMS)
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

        if cmd in ("L", "LOGIN", "ALIAS"):
            if arg_tokens:
                return None
            return complete_waits_ppn(monitor.fs, cur_tok, cur_start)

        if cmd in ("DIR", "FILES"):
            if arg_tokens:
                return None
            if cur_tok.startswith("[") or not cur_tok:
                ppn_res = complete_waits_ppn(monitor.fs, cur_tok, cur_start)
                file_res = complete_waits_filespec(monitor.fs, monitor.active_ppn, cur_tok, cur_start)
                merged = sorted(
                    set((ppn_res.matches if ppn_res else []) + (file_res.matches if file_res else [])),
                    key=str.upper,
                )
                return CompletionResult(replace_start=cur_start, matches=merged) if merged else None
            return complete_waits_filespec(monitor.fs, monitor.active_ppn, cur_tok, cur_start)

        if cmd in ("TYPE", "LIST", "DELETE", "DEL", "E", "ET", "EDIT", "TECO", "SPOOL", "XSPOOL"):
            if arg_tokens:
                return None
            return complete_waits_filespec(monitor.fs, monitor.active_ppn, cur_tok, cur_start)

        if cmd in ("COPY", "RENAME"):
            if len(arg_tokens) > 1:
                return None
            return complete_waits_filespec(monitor.fs, monitor.active_ppn, cur_tok, cur_start)

        if cmd == "PROTECT":
            if arg_tokens:
                return None
            return complete_waits_filespec(monitor.fs, monitor.active_ppn, cur_tok, cur_start)

        if cmd == "DO":
            if arg_tokens:
                return None
            return complete_waits_filespec(
                monitor.fs, monitor.active_ppn, cur_tok, cur_start, preferred_exts=("DO",)
            )

        if cmd in ("LISP", "LSP"):
            if arg_tokens:
                return None
            return complete_waits_filespec(
                monitor.fs, monitor.active_ppn, cur_tok, cur_start, preferred_exts=("LSP",)
            )

        if cmd in ("SAIL", "EXECUTE", "COMPILE"):
            if arg_tokens:
                return None
            return complete_waits_filespec(
                monitor.fs, monitor.active_ppn, cur_tok, cur_start, preferred_exts=("SAI",)
            )

        if cmd == "PUB":
            if arg_tokens:
                return None
            return complete_waits_filespec(
                monitor.fs, monitor.active_ppn, cur_tok, cur_start, preferred_exts=("PUB",)
            )

        if cmd in ("SCORE", "MUS10", "MUSIC", "MUSICV", "CONDUCTOR", "BATON"):
            if arg_tokens:
                return None
            studies = prefix_matches(cur_tok, BUILTIN_STUDIES.keys())
            f_res = complete_waits_filespec(
                monitor.fs, monitor.active_ppn, cur_tok, cur_start, preferred_exts=("SCR",)
            )
            merged = sorted(set(studies + (f_res.matches if f_res else [])), key=str.upper)
            return CompletionResult(replace_start=cur_start, matches=merged) if merged else None

        if cmd in ("HELP", "?"):
            if arg_tokens:
                return None
            matches = prefix_matches(cur_tok, HELP_TOPICS.keys())
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

        if cmd == "READ":
            if arg_tokens:
                return None
            matches = prefix_matches(cur_tok, MEMOS.keys())
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

        if cmd in ("WHO", "W", "FINGER", "F", "SEND"):
            if arg_tokens:
                return None
            matches = prefix_matches(cur_tok, list_all_prg_ids(monitor.fs))
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

        if cmd == "PONY":
            if not arg_tokens:
                matches = prefix_matches(cur_tok, ["BUY", "PAY"])
                return (
                    CompletionResult(replace_start=cur_start, matches=matches, append_space=True)
                    if matches
                    else None
                )
            if len(arg_tokens) == 1 and arg_tokens[0][0].upper() == "BUY":
                matches = prefix_matches(cur_tok, PONY_MENU.keys())
                return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
            return None

        if cmd == "WHOLINE":
            if arg_tokens:
                return None
            matches = prefix_matches(cur_tok, ["OFF", "ON"])
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

        if cmd == "SET":
            if not arg_tokens:
                matches = prefix_matches(cur_tok, ["BAUD", "SAILCHARS", "WHOLINE"])
                return (
                    CompletionResult(replace_start=cur_start, matches=matches, append_space=True)
                    if matches
                    else None
                )
            if len(arg_tokens) == 1:
                sub = arg_tokens[0][0].upper()
                if sub == "BAUD":
                    matches = prefix_matches(cur_tok, ["0", "110", "300", "1200", "9600"])
                    return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
                if sub in ("WHOLINE", "SAILCHARS"):
                    matches = prefix_matches(cur_tok, ["OFF", "ON"])
                    return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
            return None

        if cmd == "TELNET":
            if arg_tokens:
                return None
            matches = prefix_matches(cur_tok, ["360", "BALLOTS", "CIT", "LIBRARY"])
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

        return None

    return completer


def make_editor_completer() -> Completer:
    """Complete E editor commands at `E* `."""
    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=EDITOR_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            if tok0.startswith("/"):
                return None
            matches = prefix_matches(tok0, EDITOR_COMMANDS)
            if not matches:
                return None
            need_arg = {"F", "G", "I", "L", "S"}
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] in need_arg),
            )
        return None

    return completer


def make_ballots_completer() -> Completer:
    """Complete BALLOTS commands and query fields at `BALLOTS> `."""
    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=BALLOTS_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, BALLOTS_COMMANDS)
            if not matches:
                return None
            no_arg = {"BYE", "EXIT", "HELP", "LOGOFF", "QUIT", "SHOW"}
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] not in no_arg),
            )

        verb = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]

        if not arg_tokens:
            if verb in ("FIN", "FIND"):
                cands = ["CALL", "PN", "SU", "TW"]
            elif verb in ("DIS", "DISPLAY"):
                cands = ["ALL", "BRIEF", "FULL", "MARC"]
            elif verb == "LIVE":
                cands = ["OFF", "ON"]
            elif verb == "SET":
                cands = ["YEAR"]
            else:
                return None
            matches = prefix_matches(cur_tok, cands)
            return CompletionResult(replace_start=cur_start, matches=matches, append_space=True) if matches else None

        if verb == "SET" and len(arg_tokens) == 1 and arg_tokens[0][0].upper() == "YEAR":
            matches = prefix_matches(cur_tok, ["1977", "1978", "ALL"])
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
        return None

    return completer


def make_score_completer(fs: "WAITSFileSystem", active_ppn: "PPN") -> Completer:
    """Complete SCORE/MUS10 commands, studies, instruments, and SET params at `SCORE> `."""
    from waits.ccrma import BUILTIN_STUDIES, INSTRUMENT_PRESETS

    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=SCORE_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, SCORE_COMMANDS)
            if not matches:
                return None
            no_arg = {"BYE", "CLEAR", "COMPILE", "EXIT", "HELP", "LIST", "QUIT", "SPATIAL", "WAVE"}
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] not in no_arg),
            )

        verb = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]
        if arg_tokens:
            return None

        if verb in ("LOAD", "PLAY"):
            studies = prefix_matches(cur_tok, BUILTIN_STUDIES.keys())
            f_res = complete_waits_filespec(fs, active_ppn, cur_tok, cur_start, preferred_exts=("SCR",))
            merged = sorted(set(studies + (f_res.matches if f_res else [])), key=str.upper)
            return CompletionResult(replace_start=cur_start, matches=merged) if merged else None
        if verb == "SAVE":
            return complete_waits_filespec(fs, active_ppn, cur_tok, cur_start, preferred_exts=("SCR",))
        if verb in ("INS", "PATCH", "NOTE"):
            matches = prefix_matches(cur_tok, INSTRUMENT_PRESETS.keys())
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
        if verb == "SET":
            matches = prefix_matches(cur_tok, SCORE_SET_PARAMS)
            return CompletionResult(replace_start=cur_start, matches=matches, append_space=True) if matches else None
        return None

    return completer


def make_sambox_completer() -> Completer:
    """Complete SAMBOX commands and study patches at `SAMBOX> `."""
    from waits.ccrma import BUILTIN_STUDIES

    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=SAMBOX_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, SAMBOX_COMMANDS)
            if not matches:
                return None
            need_arg = {"ALLOC", "LOAD"}
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] in need_arg),
            )
        verb = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]
        if verb == "LOAD" and not arg_tokens:
            matches = prefix_matches(cur_tok, BUILTIN_STUDIES.keys())
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
        return None

    return completer


def make_conductor_completer() -> Completer:
    """Complete CONDUCTOR commands and studies at `CONDUCTOR> `."""
    from waits.ccrma import BUILTIN_STUDIES

    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=CONDUCTOR_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, CONDUCTOR_COMMANDS)
            if not matches:
                return None
            no_arg = {"BYE", "EXIT", "HELP", "PERFORM", "PLAY", "QUIT", "RENDER", "SHOW"}
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] not in no_arg),
            )
        verb = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]
        if verb == "LOAD" and not arg_tokens:
            matches = prefix_matches(cur_tok, BUILTIN_STUDIES.keys())
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
        return None

    return completer


def make_advent_completer(
    get_exits: Callable[[], Iterable[str]],
    get_room_items: Callable[[], Iterable[str]],
    get_inventory: Callable[[], Iterable[str]],
) -> Completer:
    """Complete Colossal Cave Adventure verbs and room/inventory nouns at `ADVENT> `."""
    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            cands = sorted(set(ADVENT_COMMANDS) | {e.upper() for e in get_exits()})
            return CompletionResult(replace_start=len(line), matches=cands, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            cands = sorted(set(ADVENT_COMMANDS) | {e.upper() for e in get_exits()})
            matches = prefix_matches(tok0, cands)
            if not matches:
                return None
            need_arg = {"DROP", "GET", "GO", "LIGHT", "ON", "TAKE", "UNLOCK"}
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] in need_arg),
            )

        verb = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]
        if arg_tokens:
            return None

        if verb == "GO":
            cands = sorted({e.upper() for e in get_exits()})
        elif verb in ("GET", "TAKE"):
            cands = sorted({i.upper() for i in get_room_items()})
        elif verb == "DROP":
            cands = sorted({i.upper() for i in get_inventory()})
        elif verb in ("LIGHT", "ON"):
            cands = sorted(
                {i.upper() for i in set(get_inventory()) | set(get_room_items()) if i.upper() == "LAMP"}
                or {"LAMP"}
            )
        elif verb == "UNLOCK":
            cands = ["GRATE"]
        else:
            return None
        matches = prefix_matches(cur_tok, cands)
        return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

    return completer


def make_spacewar_completer() -> Completer:
    """Complete Spacewar! commands at `SPACEWAR> `."""
    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=SPACEWAR_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, SPACEWAR_COMMANDS)
            return CompletionResult(replace_start=s0, matches=matches) if matches else None
        return None

    return completer


def make_life_completer(patterns: Iterable[str]) -> Completer:
    """Complete Game of Life commands & pattern names at `LIFE> `."""
    pat_list = sorted(patterns)

    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            return CompletionResult(replace_start=len(line), matches=LIFE_COMMANDS, append_space=False)
        if len(tokens) == 1 and not trailing_space:
            tok0, s0, _ = tokens[0]
            matches = prefix_matches(tok0, LIFE_COMMANDS)
            if not matches:
                return None
            return CompletionResult(
                replace_start=s0,
                matches=matches,
                append_space=(len(matches) == 1 and matches[0] in ("LOAD", "STEP")),
            )
        verb = tokens[0][0].upper()
        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        arg_tokens = tokens[1:] if trailing_space else tokens[1:-1]
        if verb == "LOAD" and not arg_tokens:
            matches = prefix_matches(cur_tok, pat_list)
            return CompletionResult(replace_start=cur_start, matches=matches) if matches else None
        return None

    return completer


def make_lisp_completer(interp: "Lisp16", fs: "WAITSFileSystem", active_ppn: "PPN") -> Completer:
    """Complete LISP 1.6 symbols, special forms, and DSKIN .LSP files at `* `."""
    def completer(line: str) -> Optional[CompletionResult]:
        # Check for `(DSKIN <prefix>`
        m_dskin = re.search(r"\(\s*DSKIN\s+([^\s()]*)$", line, flags=re.IGNORECASE)
        if m_dskin:
            return complete_waits_filespec(
                fs,
                active_ppn,
                m_dskin.group(1),
                m_dskin.start(1),
                preferred_exts=("LSP",),
            )

        # Complete symbol at end of line after whitespace, '(', or '\'' (or start of line)
        m_sym = re.search(r"(?:^|[\s('])([^\s()'\"]*)$", line)
        if not m_sym:
            return None
        prefix = m_sym.group(1)
        start = m_sym.start(1)
        env_syms = [str(k) for k in interp.global_env.bindings.keys()]
        cands = sorted(set(env_syms + LISP_SPECIAL_FORMS), key=str.upper)
        matches = prefix_matches(prefix, cands)
        if not matches:
            return None
        return CompletionResult(replace_start=start, matches=matches, append_space=False)

    return completer


def make_sail_completer(fs: "WAITSFileSystem", active_ppn: "PPN") -> Completer:
    """Complete .SAI files and SAIL/LEAP keywords at `SAIL> `."""
    def completer(line: str) -> Optional[CompletionResult]:
        tokens, trailing_space = _tokenize_with_offsets(line)
        if not tokens:
            f_res = complete_waits_filespec(fs, active_ppn, "", len(line), preferred_exts=("SAI",))
            cands = sorted(set(SAIL_KEYWORDS + (f_res.matches if f_res else [])), key=str.upper)
            return CompletionResult(replace_start=len(line), matches=cands, append_space=False)

        cur_tok = "" if trailing_space else tokens[-1][0]
        cur_start = len(line) if trailing_space else tokens[-1][1]
        if len(tokens) == 1 and not trailing_space:
            f_res = complete_waits_filespec(fs, active_ppn, cur_tok, cur_start, preferred_exts=("SAI",))
            kw_matches = prefix_matches(cur_tok, SAIL_KEYWORDS)
            merged = sorted(set(kw_matches + (f_res.matches if f_res else [])), key=str.upper)
            return CompletionResult(replace_start=cur_start, matches=merged) if merged else None

        matches = prefix_matches(cur_tok, SAIL_KEYWORDS)
        return CompletionResult(replace_start=cur_start, matches=matches) if matches else None

    return completer

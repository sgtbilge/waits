"""Online HELP tree, SAIL AI Lab Memos (AIM), CCRMA STAN-M summaries, NEWS & FORTUNE."""

from __future__ import annotations

from typing import Dict, List, Tuple

HELP_TOPICS: Dict[str, str] = {
    "TOPICS": """WAITS 9.18 / SU-AI ONLINE HELP TOPICS
--------------------------------------
  LOGIN      - Logging in with [PRJ,PRG] PPNs, ALIAS, KJOB
  FILES      - DIR, TYPE, COPY, RENAME, DELETE, PROTECT, SPOOL
  E          - Stanford AI Lab display-oriented page/line editor
  LISP       - Stanford LISP 1.6 interpreter & DSKIN[1,JMC] demos
  SAIL       - SAIL language (ALGOL-60 + LEAP associative triples)
  PUB        - Larry Tesler's PUB document formatter
  MUS10      - CCRMA MUS10 / MUSIC V synthesis engine
  SCORE      - Leland Smith's SCORE note-list compiler & Chowning FM
  SAMBOX     - Peter Samson's Systems Concepts Digital Synthesizer
  CONDUCTOR  - Max Mathews's Radio Baton & expressive CONDUCTOR mode
  BALLOTS    - Campus gateway to Stanford IBM 360/67 BALLOTS catalog
  PONY       - Prancing Pony vending machine & account tab
  WHO        - WHO, FINGER, SYSTAT, WHOLINE
  MAIL       - MAIL, SEND, RCV, NEWS, FORTUNE
  SAILCHARS  - SAIL 7-bit character set (α β λ π ← → ≡ ≤ ≥ ≠ ⊗)
  DEMO       - Classic SAIL programs: PARRY, ADVENT, SPACEW, LIFE

Type HELP <TOPIC> or READ AIM-1 / READ STAN-M-1.""",
    "LOGIN": """LOGIN & PROJECT-PROGRAMMER NUMBERS ([PRJ,PRG])
  L [PRJ,PRG]  or  LOGIN 1,STU   - Log into a SAIL account
  ALIAS [PRJ,PRG]                - Temporarily adopt default directory PPN
  KJOB  / LOGOUT / BYE           - Log off the KL10 monitor

Notable SAIL / CCRMA PPNs:
  [1,JMC] John McCarthy       [MUS,JC]  John Chowning
  [MUS,LCS] Leland Smith      [MUS,MVM] Max Mathews
  [MUS,BIL] Bill Schottstaedt [1,DEK]   Donald Knuth
  [1,LES] Les Earnest         [1,DON]   Don Woods
  [1,KMC] Kenneth Colby       [1,STU]   Visiting Student
  [AIM,DOC] AI Lab Memos      [DOC,MUS] CCRMA STAN-M Reports""",
    "FILES": """WAITS FILE & DIRECTORY COMMANDS
  DIR [file.ext[PRJ,PRG]]   - Directory listing (supports * and ? wildcards)
  TYPE <file>               - Type file contents (alias: LIST)
  COPY <dst>=<src>          - Copy file (or COPY <src> <dst>)
  RENAME <dst>=<src>        - Rename or move file
  DELETE <file>             - Delete file (alias: DEL)
  PROTECT <file> <code>     - Set 3-digit octal protection (e.g. 055)
  CREATE <file>             - Create/replace file directly from terminal
  SPOOL <file>              - Spool file to SAIL XGP / line printer
  DO <file>                 - Execute monitor commands from a .DO script""",
    "E": """E — STANFORD AI LAB DISPLAY EDITOR (AIM-205)
Invoke with:  E <file>   or   ET <file>
E organizes text into pages separated by form-feed (^L / \\f).
Commands at the E* prompt (with SAIL bucky-bit equivalents):
  P              Print current page with line numbers (αP)
  L [a [b]]      List line range [a..b]
  I [line]       Insert lines before <line> (end with '.' on its own line)
  A              Append lines to end of current page
  D <a [b]>      Delete line a (or lines a..b) (αD)
  F <text>       Find text across pages (αF)
  S /old/new/    Substitute on current page (or S <line> /old/new/)
  N / B / G <p>  Next page / Back page / Goto page <p> (αN / αB)
  M              Split page at current line (insert page mark)
  W              Write file to disk without exiting
  Q  / EXIT / E  Save and exit to WAITS monitor (εE)
  Q!             Quit without saving""",
    "LISP": """STANFORD LISP 1.6
Run `LISP` (or `R LISP`) for the interactive * REPL, or `LISP <file.lsp>`.
Supports QUOTE ('), COND, IF, LAMBDA, LABEL, DE/DEFUN, DF, SETQ, LET,
PROG (GO/RETURN), CAR/CDR/CAAR..CDDDR, CONS, LIST, APPEND, REVERSE,
MAPCAR, APPLY, EVAL, PUTPROP/GET, PRINT, READ, and (DSKIN file.lsp).
Try:  (DSKIN DIFF.LSP[1,JMC])  or  (DSKIN MC91.LSP[1,JMC])""",
    "SAIL": """SAIL PROGRAMMING LANGUAGE & LEAP (AIM-84 / AIM-289)
Run `SAIL <file.sai>` or `EXECUTE <file.sai>`, or `SAIL` for interactive mode.
ALGOL-60 derived language with:
  BEGIN ... END, INTEGER, REAL, STRING, BOOLEAN, ARRAY, PROCEDURE,
  FOR i ← 1 STEP 1 UNTIL 10 DO, WHILE, DO ... UNTIL, CASE ... OF,
  and LEAP associative triples:
    ITEM a, b, c;
    MAKE a ⊗ b ≡ c;     (ASCII: MAKE a ^ b == c;)
    FOREACH x | a ⊗ b ≡ x DO PRINT(x);""",
    "PUB": """PUB — DOCUMENT COMPILER BY LARRY TESLER (1972)
Run:  PUB <source.pub> [<output.doc>]
Supports .DEVICE, .PAGE FRAME, .TITLE, .CENTER, .FLUSH RIGHT, .FILL/.NOFILL,
.INDENT, .SKIP, .SECTION, .TOC, .NEXT PAGE, .FOOTNOTE, {PAGE}, {DATE}.
Try:  PUB STANM1.PUB[DOC,MUS]  or  PUB AIM205.PUB[AIM,DOC]""",
    "MUS10": """CCRMA MUS10 / MUSIC V SYNTHESIS ENGINE
Run `MUS10` (or `MUSIC` / `MUSICV` / `SCORE`) to enter the CCRMA workstation.
Features Chowning 1973 dynamic FM synthesis, Mathews MUSIC V wavetable
additive oscillators, stereo azimuth panning, Doppler trajectory, and
Schroeder reverberation — rendering directly to 16-bit PCM WAV files.""",
    "SCORE": """LELAND SMITH'S SCORE COMPILER (STAN-M-3)
Inside `SCORE` (or `SCORE <study_or_file>`):
  LOAD <study|file>   - Load FMBELL, BRASS, TURENA, STRIA, CHORAL, MUSV, etc.
  LIST                - Show SCORE note-list statements
  INS                 - Inspect instrument parameters (ratios, FM index, ADSR)
  SET <param> <val>   - Tweak CARRIER, MOD, INDEX, PEAK, ATTACK, DECAY, etc.
  COMPILE             - Compile SCORE note list to MUS10 event stream
  WAVE                - Plot ASCII waveform on terminal
  SPECTRUM            - Plot Chowning FM Bessel sideband spectrum J_n(I)
  SPATIAL             - Plot Chowning 2D quadraphonic listener room
  RENDER [name]       - Render 16-bit WAV into ~/.waits/audio/
  PLAY [note|study]   - Render & play WAV audio
  SAVE <file.scr>     - Save SCORE file to your WAITS PPN""",
    "SAMBOX": """SAMSON BOX — SYSTEMS CONCEPTS DIGITAL SYNTHESIZER (1977)
Run `SAMBOX` to open the Samson Box resource monitor (256 generators,
128 modifiers, 256K delay memory, 4 DAC channels).
Commands: STATUS, LOAD <patch>, ALLOC <gens> <mods>, PATCH, DAC / PLAY, BYE.""",
    "CONDUCTOR": """MAX MATHEWS'S RADIO BATON & CONDUCTOR MODE (STAN-M-51)
Run `CONDUCTOR` (or `BATON`) to perform a loaded score expressively:
  BATON <x> <y>   - Position baton over antenna plate (-1..1, -1..1)
                    X steers dynamics/brightness; Y steers tempo/rubato
  TEMPO <bpm>     - Base tempo in BPM
  RUBATO <0..1>   - Expressive phrase timing curve
  DYN <0.1..2.0>  - Overall dynamic multiplier
  BRIGHT <0.2..2> - FM modulation index multiplier
  SHOW            - Show ASCII Radio Baton antenna plate & score
  PERFORM / PLAY  - Render conducted performance to WAV & play""",
    "BALLOTS": """BALLOTS — STANFORD UNIVERSITY LIBRARIES (IBM 360/67 ORVYL/WYLBUR)
Run `BALLOTS` (or `LIBRARY` or `TELNET BALLOTS`) to cross the campus
gateway from SAIL's PDP-10 to Pine Hall's IBM System/360 Model 67.
Supports FIND (PN, TW, SU, CALL, Boolean AND/OR/NOT, S1 AND S2),
DISPLAY (1 / FULL / MARC / ALL), SET YEAR, and LIVE ON (Stanford SearchWorks).""",
    "PONY": """PRANCING PONY — SAIL AUTOMATED VENDING MACHINE
Commands:
  PONY              - View menu & your current PONY tab
  PONY BUY <item>   - Charge a snack/drink (YOGURT, COKE, COOKIE, COFFEE...)
  PONY PAY [amt]    - Pay down your PONY tab""",
    "WHO": """WHO, FINGER, SYSTAT & WHOLINE
  WHO [prg]         - Show jobs & terminals currently logged into SU-AI
  FINGER [prg|name] - Look up SAIL user bio, office, project & last login
  SYSTAT            - KL10 uptime, load average, core & disk stats
  WHOLINE ON|OFF    - Toggle Data Disc status wholine above prompts""",
    "MAIL": """SAIL MAIL, SEND, NEWS & FORTUNE
  MAIL              - Read mail in your inbox (marks messages read)
  SEND <prg>        - Send message to a SAIL user (e.g. SEND JC)
  NEWS              - Read SAIL / CCRMA / ARPANET wire bulletins
  FORTUNE           - Print a classic SAIL cookie / quote""",
    "SAILCHARS": """SAIL 7-BIT CHARACTER SET
Type `SAILCHARS` at the `.` prompt to print the full octal glyph chart.
Use `SET SAILCHARS ON|OFF` to switch between Unicode glyphs and ASCII.""",
    "DEMO": """CLASSIC SAIL / CCRMA DEMOS
  PARRY             - Kenneth Colby's 1972 paranoid simulation
  ADVENT            - Don Woods's 1977 SAIL expansion of Colossal Cave
  SPACEW            - PDP-1 / PDP-10 ASCII vector Spacewar!
  LIFE              - Conway's Game of Life (GLIDER, RPENTOMINO, PULSAR)""",
}

MEMOS: Dict[str, Tuple[str, str]] = {
    "AIM-1": (
        "AIM-1: A Time-Sharing Debugging System for a Small Computer (J. McCarthy, 1963)",
        """STANFORD ARTIFICIAL INTELLIGENCE PROJECT — MEMO NO. 1
Author: John McCarthy, S. Boilen, E. Fredkin, J. C. R. Licklider

Abstract:
  Describes the design of an interactive time-sharing system sharing a PDP-1
  between AI research and Patrick Suppes's computer-assisted instruction,
  supporting Philco display consoles, fast drum swapping, and online debugging.
  This experimental lineage led directly to SAIL's PDP-6 / PDP-10 WAITS.""",
    ),
    "AIM-84": (
        "AIM-84: SAIL — Stanford Artificial Intelligence Language (D. Swinehart, R. Sproull)",
        """STANFORD ARTIFICIAL INTELLIGENCE LABORATORY — MEMO AIM-84
Authors: Daniel C. Swinehart & Robert F. Sproull

Summary:
  SAIL extends ALGOL-60 with string processing, dynamic arrays, process
  coroutines, macros, and LEAP — Feldman & Rovner's associative triple store:
    ITEM x, y, z;
    MAKE x ⊗ y ≡ z;
    FOREACH w | x ⊗ y ≡ w DO ...
  Try running `SAIL LEAP.SAI[1,JMC]` on this system.""",
    ),
    "AIM-205": (
        "AIM-205: E — A Display-Oriented Text Editor (F. Wright, A. Samuel, 1973)",
        """STANFORD ARTIFICIAL INTELLIGENCE LABORATORY — MEMO AIM-205
Subject: E Display Editor for Data Disc and III Terminals

Summary:
  E edits files in random-access pages delimited by form-feeds (^L),
  maintaining a directory page at page 1 so large source files open
  instantaneously. Commands use SAIL bucky-bit chords:
    CONTROL (α)   - local screen/line motion
    META (β)      - word/page motion
    CTRL-META (ε) - file & exit operations (εE writes and exits).""",
    ),
    "AIM-289": (
        "AIM-289: SAIL User Manual (J. Reiser, Aug 1976)",
        """STANFORD ARTIFICIAL INTELLIGENCE LABORATORY — MEMO AIM-289
Title: SAIL — Reference Manual (John F. Reiser, ed.)

Covers:
  - Block structure, recursive procedures, string concatenation (&)
  - I/O channels (OPEN, LOOKUP, ENTER, OUTSTR, INCHWL)
  - LEAP items, sets, lists, and associative triples (A ⊗ O ≡ V)
  - Interface with FAIL assembler and WAITS monitor UUOs.""",
    ),
    "STAN-M-1": (
        "STAN-M-1: The Synthesis of Complex Audio Spectra by Means of FM (J. Chowning, 1973)",
        """CCRMA TECHNICAL REPORT STAN-M-1
Author: John M. Chowning (1973 / JAES Vol. 21, No. 7)

Abstract:
  Shows that frequency modulation of a sinusoidal carrier by a sinusoidal
  modulator produces sidebands whose amplitudes follow Bessel functions J_n(I)
  of the modulation index I. By making I(t) and A(t) time-varying envelopes
  and choosing harmonic or inharmonic carrier:modulator ratios (c:m):
    - c:m = 1:1 with rising index I yields brass-like spectra
    - c:m = 1:2 or 1:3 emphasizes odd/woodwind harmonics
    - c:m = 1:sqrt(2) or 1:1.414 yields inharmonic bell/gong partials.
  Try `SCORE FMBELL` and `SPECTRUM` in this emulator.""",
    ),
    "STAN-M-3": (
        "STAN-M-3: SCORE — A Musician's Approach to Computer Music (Leland Smith, 1972)",
        """CCRMA TECHNICAL REPORT STAN-M-3
Author: Leland Smith

Summary:
  SCORE accepts compact, musically intuitive note lists (rhythm shorthands
  W/H/Q/E/S, pitch names C4/FS4/BF3, dynamics, tempo curves, and parameter
  interpolations) and compiles them into numerical input decks for MUS10 /
  MUSIC V instruments.""",
    ),
    "STAN-M-5": (
        "STAN-M-5: The Systems Concepts Digital Synthesizer (Samson Box, 1977)",
        """CCRMA TECHNICAL REPORT STAN-M-5
Architect: Peter R. Samson (Systems Concepts, Inc.)

Hardware Overview:
  - 256 pipelined digital generators (oscillators / envelope ramps)
  - 128 digital modifiers (multipliers, filters, random noise, delay taps)
  - 256K 20-bit words of delay memory for reverberation & Karplus-Strong
  - 4-channel 16-bit DACs driven in real time from SAIL's PDP-10 KL10.
  Try `SAMBOX` to inspect and allocate virtual generators and modifiers.""",
    ),
    "STAN-M-51": (
        "STAN-M-51: The Conductor Program and Mechanical Batons (Max Mathews, 1989)",
        """CCRMA TECHNICAL REPORT STAN-M-51
Author: Max V. Mathews (with Bob Boie, Maureen Chowning, Richard Boulanger)

Summary:
  In the Radio Baton / Conductor paradigm, a pre-encoded score specifies the
  notes while a live performer shapes tempo, rubato, phrasing, and dynamics
  in real time by moving batons above a capacitive/RF antenna plate.
  Try `CONDUCTOR` (or `BATON`) to steer CHORAL.SCR or FMBELL.SCR interactively.""",
    ),
}

NEWS_ITEMS: List[str] = [
    "[1979-03-14] CCRMA: John Chowning's 'Stria' and 'Turenas' spatial FM tapes\n"
    "             archived on DECtape; new MUS10/SCORE examples in [MUS,JC].",
    "[1979-04-02] SAMBOX: Systems Concepts Digital Synthesizer microcode v4.2\n"
    "             installed; 256 generators online for late-night composers.",
    "[1979-05-11] BALLOTS: Stanford Libraries IBM 360/67 catalog gateway active\n"
    "             from SU-AI via `BALLOTS` / `TELNET BALLOTS`.",
    "[1979-06-08] PONY: Fresh peach yogurt and 15-cent Tab stocked in the\n"
    "             Prancing Pony vending room. Please keep your tab under $10!",
    "[1979-06-21] SAIL: Don Woods reports three new treasures verified in\n"
    "             ADVENT. Run `ADVENT` if you dare the Hall of the Mists.",
]

FORTUNES: List[str] = [
    "\"It is easier to write an incorrect program than understand a correct one.\" — Alan Perlis",
    "\"Beware of bugs in the above code; I have only proved it correct, not tried it.\" — D. Knuth",
    "\"Every program attempts to expand until it can read mail.\" — SAIL proverb",
    "\"In FM synthesis, a single carrier and modulator can hold an entire orchestra.\" — CCRMA lore",
    "\"The Data Disc never forgets, though the 3 AM hacker sometimes does.\"",
    "\"Don't forget to settle your PONY tab before Les Earnest runs the ledger.\"",
    "\"XYZZY: nothing happens here (unless you are inside the debris room).\"",
]


def get_help_text(topic: str = "") -> str:
    key = topic.strip().upper() or "TOPICS"
    if key in HELP_TOPICS:
        return HELP_TOPICS[key]
    for k, v in HELP_TOPICS.items():
        if k.startswith(key):
            return v
    return f"No HELP topic matching {topic!r}. Try HELP TOPICS."


def get_memo_text(name: str = "") -> str:
    key = name.strip().upper()
    if not key or key in ("INDEX", "LIST"):
        lines = ["AVAILABLE STANFORD AI MEMOS (AIM) & CCRMA REPORTS (STAN-M):"]
        for k, (title, _) in MEMOS.items():
            lines.append(f"  {k:<10}  {title}")
        lines.append("\nUsage: READ <MEMO-ID>  (e.g., READ STAN-M-1)")
        return "\n".join(lines)
    if key in MEMOS:
        return MEMOS[key][1]
    norm = key.replace("AIM", "AIM-").replace("--", "-")
    if norm in MEMOS:
        return MEMOS[norm][1]
    for k, (_, body) in MEMOS.items():
        if k.startswith(key):
            return body
    return f"Unknown memo {name!r}. Type READ INDEX to list available AIM/STAN-M memos."

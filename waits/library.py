"""Pre-seeded SAIL / CCRMA user accounts, library programs, memos, and mail."""

from __future__ import annotations

from typing import List

from waits.fs import PPN, UserAccount, WAITSFileSystem

DEFAULT_ACCOUNTS: List[UserAccount] = [
    UserAccount("[1,JMC]", "John McCarthy", "Serra House 208", "LISP, Formal Reasoning & Time-Sharing", pony_tab=1.35),
    UserAccount("[MUS,JC]", "John M. Chowning", "Knoll / CCRMA", "FM Synthesis, Turenas, Stria", pony_tab=0.60),
    UserAccount("[MUS,LCS]", "Leland C. Smith", "Knoll / CCRMA", "SCORE Note-List Compiler", pony_tab=0.45),
    UserAccount("[MUS,MVM]", "Max V. Mathews", "CCRMA / Bell Labs", "MUSIC V, Radio Baton & Conductor", pony_tab=0.00),
    UserAccount("[MUS,BIL]", "Bill Schottstaedt", "Knoll / CCRMA", "Pla, Sambox & FM Instruments", pony_tab=2.10),
    UserAccount("[1,DEK]", "Donald E. Knuth", "Polya Hall / SAIL", "TeX, METAFONT & Art of Computer Programming", pony_tab=0.00),
    UserAccount("[1,LES]", "Les Earnest", "SAIL Executive", "SAIL Lab Admin, FINGER & Prancing Pony", pony_tab=0.00),
    UserAccount("[1,DON]", "Don Woods", "SAIL / Serra House", "Colossal Cave Adventure & INTERCAL", pony_tab=0.90),
    UserAccount("[1,KMC]", "Kenneth Mark Colby", "Serra House", "PARRY Psychiatric Simulation", pony_tab=0.25),
    UserAccount("[1,3]", "SAIL System Library", "DC Power Lab", "System Utilities & Public Libraries", pony_tab=0.00),
    UserAccount("[AIM,DOC]", "AI Lab Memos", "SAIL Library", "Stanford AI Lab Memos (AIM)", pony_tab=0.00),
    UserAccount("[DOC,MUS]", "CCRMA Reports", "Knoll Archive", "CCRMA STAN-M Technical Reports", pony_tab=0.00),
    UserAccount("[1,STU]", "Visiting Researcher", "Terminal Room DD07", "SAIL + CCRMA Guest Account", pony_tab=0.50),
]

LISP_DIFF = """; Symbolic Differentiation in Stanford LISP 1.6 (after J. McCarthy)
(DE DIFF (E V)
  (COND
    ((ATOM E) (COND ((EQ E V) 1) (T 0)))
    ((EQ (CAR E) 'PLUS)
     (LIST 'PLUS (DIFF (CADR E) V) (DIFF (CADDR E) V)))
    ((EQ (CAR E) 'TIMES)
     (LIST 'PLUS
           (LIST 'TIMES (CADR E) (DIFF (CADDR E) V))
           (LIST 'TIMES (DIFF (CADR E) V) (CADDR E))))
    ((EQ (CAR E) 'EXPT)
     (LIST 'TIMES (CADDR E)
           (LIST 'EXPT (CADR E) (SUB1 (CADDR E)))))
    (T (LIST 'D E V))))

(PRINT (LIST 'DERIV-OF-X*X+3X '=
             (DIFF '(PLUS (TIMES X X) (TIMES 3 X)) 'X)))
(PRINT (LIST 'DERIV-OF-X^4 '= (DIFF '(EXPT X 4) 'X)))
"""

LISP_MC91 = """; McCarthy 91 Function (Stanford LISP 1.6)
(DE MC91 (N)
  (COND
    ((GREATERP N 100) (DIFFERENCE N 10))
    (T (MC91 (MC91 (PLUS N 11))))))

(PRINT (LIST 'MC91-87 '= (MC91 87)))
(PRINT (LIST 'MC91-99 '= (MC91 99)))
(PRINT (LIST 'MC91-105 '= (MC91 105)))
"""

LISP_EVAL = """; Mini Meta-Circular Lisp Evaluator in LISP 1.6
(DE MY-ASSOC (X ALIST)
  (COND ((NULL ALIST) NIL)
        ((EQ X (CAAR ALIST)) (CAR ALIST))
        (T (MY-ASSOC X (CDR ALIST)))))

(DE MY-EVAL (E ENV)
  (COND
    ((NUMBERP E) E)
    ((ATOM E) (CDR (MY-ASSOC E ENV)))
    ((EQ (CAR E) 'QUOTE) (CADR E))
    ((EQ (CAR E) 'PLUS) (PLUS (MY-EVAL (CADR E) ENV) (MY-EVAL (CADDR E) ENV)))
    ((EQ (CAR E) 'TIMES) (TIMES (MY-EVAL (CADR E) ENV) (MY-EVAL (CADDR E) ENV)))
    (T NIL)))

(PRINT (LIST 'EVAL-RESULT '=
             (MY-EVAL '(PLUS (TIMES A B) 7) '((A . 6) (B . 7)))))
"""

LISP_HANOI = """; Towers of Hanoi in Stanford LISP 1.6
(DE HANOI (N SRC DST AUX)
  (COND
    ((ZEROP N) NIL)
    (T (PROGN
         (HANOI (SUB1 N) SRC AUX DST)
         (PRINT (LIST 'MOVE 'DISK N 'FROM SRC 'TO DST))
         (HANOI (SUB1 N) AUX DST SRC)))))

(HANOI 3 'A 'C 'B)
"""

SAIL_LEAP = """COMMENT Demonstration of SAIL Language & LEAP Associative Triples (AIM-84);
BEGIN
  ITEM JOHN, LISP_LANG, FM_SYNTH, SAIL_LAB, CCRMA, CHOWNING, STANFORD;
  ITEM WORKS_AT, INVENTED, USES, LOCATED_IN;
  ITEM X;

  MAKE JOHN ⊗ INVENTED ≡ LISP_LANG;
  MAKE JOHN ⊗ WORKS_AT ≡ SAIL_LAB;
  MAKE CHOWNING ⊗ INVENTED ≡ FM_SYNTH;
  MAKE CHOWNING ⊗ WORKS_AT ≡ CCRMA;
  MAKE SAIL_LAB ⊗ LOCATED_IN ≡ STANFORD;
  MAKE CCRMA ⊗ LOCATED_IN ≡ STANFORD;

  PRINT("=== SAIL LEAP ASSOCIATIVE TRIPLE QUERY ===", CRLF);
  FOREACH X | X ⊗ LOCATED_IN ≡ STANFORD DO
    PRINT("AT STANFORD: ", X, CRLF);
  FOREACH X | CHOWNING ⊗ INVENTED ≡ X DO
    PRINT("CHOWNING INVENTED: ", X, CRLF);
  FOREACH X | JOHN ⊗ INVENTED ≡ X DO
    PRINT("MCCARTHY INVENTED: ", X, CRLF);
END;
"""

SAIL_SIEVE = """COMMENT Sieve of Eratosthenes in SAIL (Stanford AI Language);
BEGIN
  INTEGER N, I, J, COUNT;
  INTEGER ARRAY PRIME[1:60];
  N ← 60;
  FOR I ← 2 STEP 1 UNTIL N DO PRIME[I] ← 1;
  FOR I ← 2 STEP 1 UNTIL 8 DO
    IF PRIME[I] = 1 THEN
      FOR J ← I * I STEP I UNTIL N DO
        PRIME[J] ← 0;
  COUNT ← 0;
  PRINT("SAIL PRIMES <= 60:", CRLF);
  FOR I ← 2 STEP 1 UNTIL N DO
    IF PRIME[I] = 1 THEN BEGIN
      PRINT(I, " ");
      COUNT ← COUNT + 1;
    END;
  PRINT(CRLF, "TOTAL PRIMES: ", COUNT, CRLF);
END;
"""

SAIL_FMPLOT = """COMMENT Chowning FM Sideband Instantaneous Phase Demo in SAIL;
BEGIN
  INTEGER K;
  REAL FC, FM, IDX, T, Y;
  FC ← 440.0;
  FM ← 440.0;
  IDX ← 3.0;
  PRINT("CHOWNING FM WAVEFORM SAMPLE (FC=440, FM=440, I=3.0):", CRLF);
  FOR K ← 0 STEP 1 UNTIL 12 DO BEGIN
    T ← K * 0.0002;
    Y ← SIN(6.28318 * FC * T + IDX * SIN(6.28318 * FM * T));
    PRINT("K=", K, "  Y=", Y, CRLF);
  END;
END;
"""

PUB_STANM1 = """.DEVICE LPT
.PAGE FRAME 55 HIGH 70 WIDE
.TITLE STAN-M-1: FM SYNTHESIS AT CCRMA (JOHN M. CHOWNING)
.CENTER
STANFORD UNIVERSITY — CENTER FOR COMPUTER RESEARCH IN MUSIC AND ACOUSTICS
.CENTER
TECHNICAL REPORT STAN-M-1 (CLEAN-ROOM SUMMARY)
.SKIP 1
.TOC
.SECTION INTRODUCTION TO FREQUENCY MODULATION
.FILL
John Chowning discovered at the Stanford AI Lab that modulating the frequency
of an audio carrier oscillator by a second audio-rate oscillator produces rich
harmonic and inharmonic spectra controlled by a single modulation index I.
As I increases dynamically over the duration of a note, energy spreads outward
into sidebands governed by Bessel functions J_n(I).
.SECTION CARRIER TO MODULATOR RATIOS
.NOFILL
  1 : 1      Brass & trumpet-like harmonic families
  1 : 2      Hollow clarinet / odd-harmonic woodwinds
  1 : 1.414  Inharmonic metallic bells and gongs
  1 : 1.618  Golden-ratio partials (used in Stria)
.FILL
.SECTION MUS10 AND SCORE WORKFLOW
Composers write instrument definitions in MUS10 and note lists in Leland Smith's
SCORE compiler on SAIL's PDP-10 under WAITS, then audition synthesized audio
over the CCRMA DACs or the Samson Box digital synthesizer.
.FOOTNOTE Page {PAGE} formatted by PUB (Larry Tesler, SAIL 1972).
"""

PUB_AIM205 = """.DEVICE LPT
.PAGE FRAME 55 HIGH 70 WIDE
.TITLE AIM-205: E DISPLAY EDITOR — STANFORD AI LAB
.CENTER
STANFORD ARTIFICIAL INTELLIGENCE LABORATORY
.CENTER
E DISPLAY-ORIENTED TEXT EDITOR (MEMO AIM-205)
.SKIP 1
.SECTION PAGE ARCHITECTURE
E stores source files as numbered pages separated by ASCII form-feeds (^L).
Page 1 holds a table-of-contents directory so Data Disc terminals can open
multi-thousand-line SAIL and FAIL files almost instantaneously.
.SECTION BUCKY-BIT COMMANDS
The SAIL Space-Cadet keyboard supplies CONTROL (α) and META (β) bits
allowing single-chord line editing, forward/backward search, and page jumps.
.NEXT PAGE
.SECTION USING E IN THIS EMULATOR
At the WAITS monitor prompt, type `E FOO.SAI` to open or create a file.
Use P to print the page, I to insert, D to delete, N/B to turn pages,
and Q or EXIT to write back to your [PRJ,PRG] directory.
"""

PUB_MEMO = """.DEVICE LPT
.TITLE VISITING RESEARCHER MEMO — SU-AI
.CENTER
NOTES ON WAITS + CCRMA + DTSS
.SKIP 1
.SECTION TWO COASTS, ONE FRIENDSHIP
While Jon Appleton and Sydney Alonso built the Dartmouth Digital Synthesizer
on DTSS at Kiewit, John Chowning and Max Mathews pioneered FM synthesis and
MUSIC V / MUS10 / Conductor at Stanford's SAIL and CCRMA.
"""

SCR_FMBELL = """PRECEDE;
COMMENT Chowning 1973 FM Tubular Bell Study (c:m = 1:1.414, high peak index);
TEMPO 72;
PLAY;
FMBELL 0.00 2.40 C4 0.85 1.0 1.414 7.5;
FMBELL 0.80 2.40 G4 0.78 1.0 1.414 7.5;
FMBELL 1.60 2.80 E5 0.82 1.0 1.414 8.0;
FMBELL 2.50 3.20 C5 0.90 1.0 1.414 8.5;
FINISH;
"""

SCR_BRASS = """PRECEDE;
COMMENT Chowning 1973 Dynamic FM Brass Fanfare (c:m = 1:1, rising index);
TEMPO 108;
PLAY;
BRASS 0.00 0.50 C4 0.80;
BRASS 0.50 0.50 G4 0.82;
BRASS 1.00 0.50 C5 0.88;
BRASS 1.50 1.50 E5 0.92;
FINISH;
"""

SCR_TURENA = """PRECEDE;
COMMENT Homage to John Chowning's Turenas (1972) — Spatial FM & Moving Trajectory;
TEMPO 80;
PLAY;
TURENA 0.00 1.80 D4 0.82 -0.80 0.80;
TURENA 0.90 1.80 A4 0.78 0.80 -0.80;
TURENA 1.80 2.20 F4+14C 0.85 -0.60 0.90;
TURENA 2.60 2.60 C5 0.88 0.90 0.00;
FINISH;
"""

SCR_STRIA = """PRECEDE;
COMMENT Homage to John Chowning's Stria (1977) — Golden Ratio Phi (1.618) FM;
TEMPO 60;
PLAY;
STRIA 0.00 3.00 A3 0.75 1.0 1.618 4.2;
STRIA 1.20 3.00 E4 0.72 1.0 1.618 4.8;
STRIA 2.40 3.50 CS5 0.70 1.618 2.618 5.4;
FINISH;
"""

SCR_CHORAL = """PRECEDE;
COMMENT Max Mathews Conductor Study — Bach/CCRMA Four-Measure Chorale;
TEMPO 84;
PLAY;
CLARIN 0.00 0.80 C4 0.72;
CLARIN 0.80 0.80 E4 0.76;
CLARIN 1.60 0.80 G4 0.82;
CLARIN 2.40 1.00 A4 0.86;
CLARIN 3.40 0.80 G4 0.80;
CLARIN 4.20 1.40 C5 0.90;
FINISH;
"""

SCR_MUSV = """PRECEDE;
COMMENT Max Mathews MUSIC V Additive Harmonic Wavetable Study;
TEMPO 96;
PLAY;
MUSV 0.00 0.75 A4 0.80;
MUSV 0.75 0.75 B4 0.82;
MUSV 1.50 0.75 CS5 0.85;
MUSV 2.25 1.25 E5 0.90;
FINISH;
"""

DO_STARTUP = """WHO
FINGER JC
PONY
"""


def seed_default_library(fs: WAITSFileSystem) -> None:
    """Populate initial SAIL / CCRMA accounts, library files, and welcome mail."""
    for acc in DEFAULT_ACCOUNTS:
        fs.ensure_account(acc)

    jmc = PPN("1", "JMC")
    jc = PPN("MUS", "JC")
    mvm = PPN("MUS", "MVM")
    sys_ppn = PPN("1", "3")
    aim_ppn = PPN("AIM", "DOC")
    doc_mus = PPN("DOC", "MUS")
    stu = PPN("1", "STU")

    seeds = [
        ("DIFF", "LSP", jmc, LISP_DIFF),
        ("MC91", "LSP", jmc, LISP_MC91),
        ("EVAL", "LSP", jmc, LISP_EVAL),
        ("LEAP", "SAI", jmc, SAIL_LEAP),
        ("HANOI", "LSP", sys_ppn, LISP_HANOI),
        ("SIEVE", "SAI", sys_ppn, SAIL_SIEVE),
        ("FMPLOT", "SAI", jc, SAIL_FMPLOT),
        ("FMBELL", "SCR", jc, SCR_FMBELL),
        ("BRASS", "SCR", jc, SCR_BRASS),
        ("TURENA", "SCR", jc, SCR_TURENA),
        ("STRIA", "SCR", jc, SCR_STRIA),
        ("CHORAL", "SCR", mvm, SCR_CHORAL),
        ("MUSV", "SCR", mvm, SCR_MUSV),
        ("AIM205", "PUB", aim_ppn, PUB_AIM205),
        ("STANM1", "PUB", doc_mus, PUB_STANM1),
        ("MEMO", "PUB", stu, PUB_MEMO),
        ("TOUR", "DO", stu, DO_STARTUP),
        ("NOTES", "TXT", stu, "Welcome to SAIL / WAITS 9.18!\fPage 2: Try SCORE FMBELL or LISP DIFF.LSP[1,JMC].\n"),
    ]

    for name, ext, ppn, content in seeds:
        if fs.read_file(name, ext, ppn) is None:
            fs.write_file(
                name,
                ext,
                ppn,
                content,
                e_formatted=(ext == "TXT"),
                persist=False,
            )

    if not fs.get_mail("STU"):
        fs.send_mail(
            jc,
            "STU",
            "Welcome to CCRMA & SAIL!",
            "Try `SCORE FMBELL` or `SCORE TURENA` to hear Chowning FM synthesis,\n"
            "or `CONDUCTOR` to try Max Mathews's Radio Baton score performance!",
        )
        fs.send_mail(
            PPN("1", "LES"),
            "STU",
            "Prancing Pony Account",
            "Your PONY tab is open ($0.50). Try `WHO` and `FINGER` to see who is\n"
            "awake in the AI Lab, or `BALLOTS` to search Stanford's IBM 360/67 catalog.",
        )

    fs.save()

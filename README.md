# WAITS — Stanford AI Lab (SAIL) & CCRMA Time-Sharing System Emulator

Zero-dependency Python 3 clean-room emulator of Stanford's **WAITS** (*West-coast Academic Interactive Time-Sharing*) operating system on SAIL's PDP-10 (`SU-AI`), paired with the **CCRMA** computer music stack, AI Lab languages (`LISP 1.6`, `SAIL`/`LEAP`, `PUB`), the **`E`** display editor, the **BALLOTS** IBM 360/67 Stanford library gateway, classic SAIL demos, a cross-platform CRT web app (`waits_app.py`), and a native macOS SwiftUI terminal app (`macOS/WAITSTerminal.xcodeproj`).

Designed as the West-Coast historical counterpart to [`sgtbilge/dtss`](https://github.com/sgtbilge/dtss) (Dartmouth Time-Sharing System).

---

## Quick Start (`waits.py`)

```bash
python3 waits.py                   # Interactive SU-AI WAITS 9.18 login (type L [1,STU])
python3 waits.py --demo            # Auto-login as [1,STU] (Visiting Researcher)
python3 waits.py --ppn [MUS,JC]    # Auto-login as John Chowning [MUS,JC]
python3 waits.py --tty --baud 110  # Uppercase 110-baud Model 33 Teletype mode
python3 waits.py --live-catalog    # Default BALLOTS to live Stanford SearchWorks JSON
```

**CLI Flags:** `--data-dir <dir>` (default `~/.waits`), `--demo`, `--ppn <[PRJ,PRG]>`, `--baud <0|110|300|1200>`, `--tty`, `--no-wholine`, `--ascii`, `--live-catalog`, `--line <id>` (default `DD07`).

*(Type `KJOB`, `LOGOUT`, `BYE`, or `EXIT`, or press `Ctrl-D` anytime to log off; press `Ctrl-C` for `CALL` break.)*

---

## Documentation

- [WAITS Monitor, SAIL Character Set & `E` Editor Guide](docs/WAITS_MONITOR_AND_E.md) — `[PRJ,PRG]` PPNs, `.` monitor commands, octal SAIL glyph table, `PONY` ledger, and `E` page editor walkthrough.
- [CCRMA Computer Music Guide](docs/CCRMA_MUSIC_GUIDE.md) — `SCORE` / `MUS10` / `MUSIC V` synthesis, Chowning FM instruments, Bessel `SPECTRUM`, `SAMBOX` 256-generator monitor, and Max Mathews `CONDUCTOR` / Radio Baton mode.
- [Stanford LISP 1.6, SAIL (LEAP) & `PUB` Guide](docs/LANGUAGES_AND_PUB.md) — `LISP` special forms & `DSKIN`, `SAIL` / `LEAP` associative triples, and Larry Tesler's `PUB` document compiler.
- [`BALLOTS` Library Gateway & Classic SAIL Demos](docs/BALLOTS_AND_DEMOS.md) — IBM 360/67 `BALLOTS` search & Stanford SearchWorks bridge, `PARRY`, `ADVENT`, `SPACEW`, and `LIFE`.
- [Architecture & Developer Guide](docs/ARCHITECTURE.md) — System architecture diagram, module responsibilities, CCRMA WAV signaling protocol, disk persistence, and macOS/Python build guide.

---

## Pre-seeded SAIL & CCRMA `[PRJ,PRG]` Accounts

| PPN | Name | Office / Lab | Notable Files |
|---|---|---|---|
| `[1,JMC]` | John McCarthy | Serra House 208 | `DIFF.LSP`, `MC91.LSP`, `EVAL.LSP`, `LEAP.SAI` |
| `[MUS,JC]` | John M. Chowning | Knoll / CCRMA | `FMBELL.SCR`, `BRASS.SCR`, `TURENA.SCR`, `STRIA.SCR`, `FMPLOT.SAI` |
| `[MUS,LCS]` | Leland C. Smith | Knoll / CCRMA | `SCORE` note-list examples |
| `[MUS,MVM]` | Max V. Mathews | CCRMA / Bell Labs | `CHORAL.SCR`, `MUSV.SCR` |
| `[MUS,BIL]` | Bill Schottstaedt | Knoll / CCRMA | Samson Box / Pla tools |
| `[1,DEK]` | Donald E. Knuth | Polya Hall / SAIL | TeX / ACP archive |
| `[1,LES]` | Les Earnest | SAIL Executive | `FINGER`, Prancing Pony (`PONY`) ledger |
| `[1,DON]` | Don Woods | SAIL / Serra House | `ADVENT` |
| `[1,KMC]` | Kenneth Mark Colby | Serra House | `PARRY` |
| `[AIM,DOC]` | AI Lab Memos | SAIL Library | `AIM205.PUB` |
| `[DOC,MUS]` | CCRMA Reports | Knoll Archive | `STANM1.PUB` |
| `[1,STU]` | Visiting Researcher | Terminal Room DD07 | `MEMO.PUB`, `TOUR.DO`, `NOTES.TXT` |

*(All files, mail, and PONY balances persist in `~/.waits/waits_disk.json`, or use `--data-dir`.)*

---

## Key Subsystems & Interactive Walkthroughs

### 1. CCRMA Computer Music Stack (`SCORE` / `MUS10` / `MUSICV` / `SAMBOX` / `CONDUCTOR`)

Pure-Python 3 DSP engine implementing Chowning's 1973 dynamic FM synthesis, Mathews's `MUSIC V` additive wavetables, quadraphonic spatial panning, Schroeder reverb, Bessel $J_n(I)$ sideband analysis, and 16-bit stereo `.wav` rendering into `~/.waits/audio/`:

```text
SCORE FMBELL
SPECTRUM          ! Chowning FM Bessel sideband bar chart J_n(I)
WAVE              ! ASCII time-domain oscilloscope
PLAY              ! Synthesizes 16-bit stereo WAV & plays audio
LOAD TURENA
SPATIAL           ! Quadraphonic listener-room trajectory plot
PLAY
BYE
```

- **Samson Box Monitor (`SAMBOX`):** Inspect and allocate 256 digital generators, 128 modifiers, and 256K delay memory, then render to DAC (`DAC`).
- **Max Mathews Radio Baton (`CONDUCTOR` / `BATON`):** Steer tempo, rubato, dynamics, and brightness across an ASCII capacitive antenna plate (`BATON 0.6 0.4`, `PERFORM`).

### 2. Stanford AI Lab Languages & Tools (`LISP`, `SAIL`, `PUB`, `E`)

- **Stanford LISP 1.6 (`LISP`):** Full S-expression evaluator (`QUOTE`, `COND`, `LAMBDA`, `LABEL`, `DE`/`DEFUN`, `PROG`/`GO`/`RETURN`, `MAPCAR`, `PUTPROP`/`GET`, `DSKIN`):
  ```text
  LISP DIFF.LSP[1,JMC]
  LISP MC91.LSP[1,JMC]
  ```
- **SAIL Language & LEAP Triples (`SAIL`):** ALGOL-60 derived blocks, recursive `PROCEDURE`s, SAIL glyphs (`←`, `≠`, `≤`, `≥`, `∧`, `∨`, `¬`, `⊗`, `≡`), and Feldman/Rovner's LEAP associative triple store (`ITEM`, `MAKE`, `ERASE`, `FOREACH`):
  ```text
  SAIL LEAP.SAI[1,JMC]
  SAIL SIEVE.SAI[1,3]
  ```
- **PUB Document Compiler (`PUB`):** Larry Tesler's 1972 formatter (`PUB STANM1.PUB[DOC,MUS]`, `PUB AIM205.PUB[AIM,DOC]`).
- **`E` Display Editor (`E <file>`):** Page-oriented editor (`\f` form-feeds) with `P`, `L`, `I`, `A`, `D`, `F`, `S /old/new/`, `N`/`B`/`G`, `M` (insert page mark), `W`, `Q`/`EXIT`.

### 3. Stanford Library `BALLOTS` Gateway (IBM 360/67 `ORVYL`/`WYLBUR`)

Cross the simulated campus network gateway from `SU-AI` to Pine Hall's IBM System/360 Model 67 (`BALLOTS`, `LIBRARY`, or `TELNET BALLOTS`):

```text
BALLOTS
FIN PN CHOWNING
DIS FULL 1
DIS MARC 1
LIVE ON           ! Optional live read-only bridge to searchworks.stanford.edu
BYE
```

### 4. SAIL Culture & Classic Demos

- `WHO`, `FINGER JC`, `SYSTAT`, `WHOLINE ON|OFF`, `SAILCHARS`
- `MAIL`, `SEND JC`, `NEWS`, `FORTUNE`, `PONY` (`PONY BUY YOGURT`, `PONY PAY`)
- `READ AIM-1`, `READ STAN-M-1`, `HELP TOPICS`
- `PARRY` (Kenneth Colby, 1972), `ADVENT` (Don Woods, 1977), `SPACEW` (Spacewar!), `LIFE`

---

## Historical Accuracy Note

This repository is a clean-room behavioral Python 3 reconstruction modeled from published Stanford AI Lab Memos (AIMs), CCRMA Technical Reports (`STAN-M`), and historical documentation—rather than booted KA10/KL10 binary tapes. The package layout (`waits/` + `waits.py`) is structured so a future bare-metal PDP-10/PDP-1 hardware layer can sit cleanly alongside `waits/` (just as `ge265/` sits alongside `dtss/` in [`sgtbilge/dtss`](https://github.com/sgtbilge/dtss)).

---

## Desktop Apps (macOS, Windows & Linux)

### Native macOS App (`macOS/WAITSTerminal.xcodeproj`)

Native SwiftUI terminal app wrapping `waits.py` in a real POSIX `forkpty` with 5 display themes (`Data Disc (P4)`, `III Vector (P31)`, `Tektronix 4010`, `P3 Amber`, `Model 33 TTY`), CRT optics calibration, a one-click **SAIL Glyph** bar, Guided Tour menu, hardware LEDs (`PWR`/`ONL`/`TX`/`RX`/`BEL`/`DAC`), and `AVAudioPlayer` playback of CCRMA `.wav` renders:

```bash
python3 macOS/generate_icon.py
xcodegen generate --spec macOS/project.yml --project macOS
xcodebuild -project "macOS/WAITSTerminal.xcodeproj" -scheme WAITSTerminal -configuration Debug -derivedDataPath "macOS/build/DerivedData" build
open "macOS/build/DerivedData/Build/Products/Debug/WAITS Terminal.app"
```

### Cross-Platform CRT Window (`waits_app.py`)

- **Windows:** Double-click `windows/WAITS Terminal.bat` or run `powershell -ExecutionPolicy Bypass -File "windows\WAITS Terminal.ps1"`
- **Linux:** Run `./linux/waits-terminal.sh` (or `./linux/install-desktop.sh`)
- **Direct Python:** `python3 waits_app.py`

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Repository Structure

```text
waits.py                 # WAITS 9.18 CLI entrypoint
waits_app.py             # Cross-platform CRT desktop window app
docs/                    # User & developer guides
  WAITS_MONITOR_AND_E.md # Monitor, PPNs, SAIL 7-bit chars & E editor guide
  CCRMA_MUSIC_GUIDE.md   # SCORE, MUS10, MUSIC V, SAMBOX & CONDUCTOR guide
  LANGUAGES_AND_PUB.md   # Stanford LISP 1.6, SAIL/LEAP & PUB guide
  BALLOTS_AND_DEMOS.md   # BALLOTS 360/67 catalog & PARRY/ADVENT/SPACEW/LIFE
  ARCHITECTURE.md        # Architecture diagram, audio protocol & build guide
waits/
  sail_chars.py          # SAIL 7-bit character set & glyph normalization
  tty.py                 # Terminal/TTY I/O, baud pacing & wholine
  fs.py                  # [PRJ,PRG] filesystem, mail spool & PONY ledger
  help_docs.py           # Online HELP, AIM/STAN-M memos, NEWS & FORTUNE
  editor.py              # E display-oriented page/line editor (AIM-205)
  library.py             # Pre-seeded SAIL & CCRMA accounts and programs
  ccrma.py               # MUS10 / MUSIC V, SCORE, Bessel, SAMBOX & CONDUCTOR
  lisp16.py              # Stanford LISP 1.6 interpreter
  sail_lang.py           # SAIL language & LEAP associative triple store
  pub.py                 # Larry Tesler's PUB document compiler
  ballots.py             # IBM 360/67 BALLOTS catalog + live SearchWorks bridge
  demos.py               # PARRY, Don Woods ADVENT, Spacewar! & Life
  monitor.py             # SU-AI WAITS 9.18 KL10 monitor executive
  webapp.py              # Localhost HTTP/SSE server & PTY/pipe bridge
  webapp_ui.html         # Zero-dependency Data Disc / III CRT web UI
tests/
  test_waits.py          # Unittest suite covering all WAITS & CCRMA modules
macOS/                   # Native SwiftUI macOS app (WAITSTerminal.xcodeproj)
windows/                 # Windows .bat and PowerShell launchers
linux/                   # Linux launcher & .desktop installer
```

---

## Historical Sources & Credits

- **Stanford Artificial Intelligence Laboratory (SAIL):** John McCarthy, Les Earnest, Daniel C. Swinehart, Robert F. Sproull, John F. Reiser, Frank Wright, Arthur L. Samuel, Larry Tesler, Kenneth Mark Colby, and Don Woods.
- **Center for Computer Research in Music and Acoustics (CCRMA):** John M. Chowning, Leland C. Smith, Max V. Mathews, Peter R. Samson, Gareth Loy, James A. Moorer, and Bill Schottstaedt.
- **Stanford University Libraries:** The BALLOTS / RLIN team (IBM 360/67 ORVYL/WYLBUR) and Stanford Libraries' public SearchWorks endpoint (`searchworks.stanford.edu`), queried read-only when `LIVE ON` or `--live-catalog` is used.
- **Companion Project:** [`sgtbilge/dtss`](https://github.com/sgtbilge/dtss) (Dartmouth Time-Sharing System 1965 GE-265 & 1979/80 SIMON emulators).

## License

Released under the [MIT License](LICENSE).

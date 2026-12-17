# WAITS 9.18 Monitor, SAIL Character Set & `E` Editor Guide

This guide covers the **WAITS 9.18** (`SU-AI`) KL10 monitor executive, `[PRJ,PRG]` Project-Programmer Numbers, SAIL's 7-bit character set, the Prancing Pony (`PONY`) ledger, and Stanford's **`E`** display-oriented page/line editor.

---

## 1. Logging In & `[PRJ,PRG]` PPNs

WAITS identifies directories and users by a **Project-Programmer Number** (`[PRJ,PRG]`), where each component is 1–3 alphanumeric characters (normalized to uppercase).

```text
STANFORD ARTIFICIAL INTELLIGENCE LABORATORY — WAITS 9.18 / KL10 (SU-AI)
LINE DD07   ...   LOAD 1.42
Type `L [1,STU]` to log in (or LOGIN [PRJ,PRG]), `HELP` for commands.
```

- `L [1,STU]` or `LOGIN 1,STU` — Log into `[1,STU]`.
- `LOGIN MUS,JC` — Log into John Chowning's CCRMA directory.
- `ALIAS [1,JMC]` — Temporarily adopt `[1,JMC]` as your default directory PPN without changing your login identity.
- `KJOB`, `K`, `LOGOUT`, `BYE`, or `EXIT` — Log off the KL10 monitor.

### Pre-seeded SAIL & CCRMA Accounts

| PPN | Full Name | Office / Location | Project Focus | Initial PONY Tab |
|---|---|---|---|---|
| `[1,JMC]` | John McCarthy | Serra House 208 | LISP, Formal Reasoning & Time-Sharing | `$1.35` |
| `[MUS,JC]` | John M. Chowning | Knoll / CCRMA | FM Synthesis, *Turenas*, *Stria* | `$0.60` |
| `[MUS,LCS]` | Leland C. Smith | Knoll / CCRMA | SCORE Note-List Compiler | `$0.45` |
| `[MUS,MVM]` | Max V. Mathews | CCRMA / Bell Labs | MUSIC V, Radio Baton & Conductor | `$0.00` |
| `[MUS,BIL]` | Bill Schottstaedt | Knoll / CCRMA | Pla, Sambox & FM Instruments | `$2.10` |
| `[1,DEK]` | Donald E. Knuth | Polya Hall / SAIL | TeX, METAFONT & Art of Computer Programming | `$0.00` |
| `[1,LES]` | Les Earnest | SAIL Executive | SAIL Lab Admin, FINGER & Prancing Pony | `$0.00` |
| `[1,DON]` | Don Woods | SAIL / Serra House | Colossal Cave Adventure & INTERCAL | `$0.90` |
| `[1,KMC]` | Kenneth Mark Colby | Serra House | PARRY Psychiatric Simulation | `$0.25` |
| `[1,3]` | SAIL System Library | DC Power Lab | System Utilities & Public Libraries | `$0.00` |
| `[AIM,DOC]` | AI Lab Memos | SAIL Library | Stanford AI Lab Memos (AIM) | `$0.00` |
| `[DOC,MUS]` | CCRMA Reports | Knoll Archive | CCRMA STAN-M Technical Reports | `$0.00` |
| `[1,STU]` | Visiting Researcher | Terminal Room DD07 | SAIL + CCRMA Guest Account | `$0.50` |

---

## 2. Monitor Command Reference (`.` Prompt)

When `WHOLINE` is enabled, each `.` prompt is preceded by a Data Disc status line:

```text
[JOB 14 [1,STU]   DD07 MONITOR  LOAD 1.42  DK:036  13:46]
.
```

### Session, Status & Culture

| Command | Description |
|---|---|
| `L [PRJ,PRG]` / `LOGIN [PRJ,PRG]` | Log into a WAITS account |
| `ALIAS [PRJ,PRG]` | Show or change active default directory PPN |
| `KJOB` / `K` / `LOGOUT` / `BYE` | Log off SU-AI |
| `WHO [filter]` / `W [filter]` | List active jobs across `DD02`–`DD19`, `III1`, and `IMP0` |
| `FINGER [prg\|name\|ppn]` / `F` | Look up user bio, office, project, PONY tab & last login |
| `SYSTAT` | Display KL10 uptime, load average, job count & disk ops |
| `DAYTIME` / `TIME` | Print current date and time |
| `WHOLINE ON\|OFF` | Toggle the Data Disc status wholine |
| `SAILCHARS` | Print the full octal SAIL 7-bit character set chart |
| `HELP [topic]` / `?` | Display online documentation (`HELP TOPICS` for list) |
| `READ [memo-id]` | Read AI Lab Memos (`AIM-1`, `AIM-84`, `AIM-205`, `AIM-289`) & CCRMA Reports (`STAN-M-1`, `STAN-M-3`, `STAN-M-5`, `STAN-M-51`) |
| `NEWS` | Read SAIL / CCRMA / ARPANET bulletins |
| `FORTUNE` | Print a classic SAIL cookie / quote |
| `SET BAUD <n>` | Set terminal output pacing (`0`, `110`, `300`, `1200`) |
| `SET WHOLINE ON\|OFF` | Enable or disable status wholine |
| `SET SAILCHARS ON\|OFF` | Render SAIL glyphs as Unicode (`ON`) or ASCII fallbacks (`OFF`) |

### Files, Printing & Batch Scripts

Filenames follow PDP-10 6.3 conventions: `NAME.EXT[PRJ,PRG]` (e.g., `DIFF.LSP[1,JMC]`).

| Command | Description |
|---|---|
| `DIR [spec]` / `FILES [spec]` | Directory listing (supports `*` and `?` wildcards, e.g. `DIR [1,JMC]`) |
| `TYPE <file>` / `LIST <file>` | Print file contents (`\f` rendered as `--- [PAGE BREAK] ---`) |
| `COPY <dst>=<src>` (or `COPY <src> <dst>`) | Copy a file within or across PPNs |
| `RENAME <dst>=<src>` (or `RENAME <src> <dst>`) | Rename or move a file |
| `DELETE <file>` / `DEL <file>` | Delete a file |
| `PROTECT <file> <octal>` | Set 3-digit octal protection code (e.g. `055`, `077`) |
| `CREATE <file>` | Create a file directly from terminal input (end with `.` alone) |
| `SPOOL <file>` / `XSPOOL <file>` | Queue file for the SAIL XGP / line printer |
| `DO <script.do>` | Execute monitor commands sequentially from a `.DO` file (e.g. `DO TOUR`) |

### Mail & Prancing Pony (`PONY`)

| Command | Description |
|---|---|
| `MAIL` / `RCV` | Read messages in your inbox and mark them read |
| `SEND <prg> [message]` | Send mail to a SAIL user (e.g. `SEND JC`) |
| `PONY` | View the Prancing Pony vending menu and your current tab |
| `PONY BUY <item>` | Charge `YOGURT` (`$0.35`), `COKE` (`$0.25`), `TAB` (`$0.15`), `COOKIE` (`$0.20`), `COFFEE` (`$0.10`), `APPLE` (`$0.15`), or `BAGEL` (`$0.30`) |
| `PONY PAY [amount]` | Pay off your PONY tab completely or by a specified amount |

### Subsystems & Programs

Any subsystem can be invoked directly or with `R <prog>` / `RUN <prog>`:
- `E <file>` / `ET <file>` / `EDIT <file>` — Launch the **E** display editor
- `LISP [file.lsp]` — Stanford LISP 1.6 REPL or file execution
- `SAIL [file.sai]` — SAIL language & LEAP executor
- `PUB <in.pub> [out.doc]` — Larry Tesler's PUB document formatter
- `SCORE [study|file]` / `MUS10` / `MUSIC` / `MUSICV` — CCRMA synthesis workstation
- `SAMBOX` — Samson Box 256-generator digital synthesizer monitor
- `CONDUCTOR [study]` / `BATON` — Max Mathews's Radio Baton expressive performance mode
- `BALLOTS` / `LIBRARY` / `TELNET BALLOTS` — Stanford IBM 360/67 library catalog gateway
- `PARRY`, `ADVENT`, `SPACEW`, `LIFE` — Classic SAIL demos

---

## 3. SAIL 7-Bit Character Set (`waits/sail_chars.py`)

SAIL Data Disc and III terminals mapped ASCII control positions (`001`–`037` octal) and `136`, `137`, `175` to mathematical and logical glyphs. The emulator supports both Unicode entry (including the quick-insert bar in the desktop/web UIs) and ASCII fallbacks:

| Octal | Glyph | Name | ASCII Fallback |
|---|---|---|---|
| `001` | `↓` | DOWN ARROW | `v` |
| `002` | `α` | ALPHA | `ALPHA` |
| `003` | `β` | BETA | `BETA` |
| `004` | `∧` | LOGICAL AND | `&` |
| `005` | `¬` | LOGICAL NOT | `~` |
| `006` | `ε` | EPSILON | `EPS` |
| `007` | `π` | PI | `PI` |
| `010` | `λ` | LAMBDA | `LAMBDA` |
| `011` | `γ` | GAMMA | `GAMMA` |
| `012` | `δ` | DELTA | `DELTA` |
| `013` | `∫` | INTEGRAL | `INT` |
| `014` | `±` | PLUS-MINUS | `+/-` |
| `015` | `⊕` | CIRCLE PLUS | `(+)` |
| `016` | `∞` | INFINITY | `INF` |
| `017` | `∂` | PARTIAL DERIV | `d/d` |
| `020` | `⊂` | SUBSET OF | `<=` |
| `021` | `⊃` | SUPERSET OF | `>=` |
| `022` | `∩` | INTERSECTION | `AND` |
| `023` | `∪` | UNION | `OR` |
| `024` | `∀` | FOR ALL | `FORALL` |
| `025` | `∃` | THERE EXISTS | `EXISTS` |
| `026` | `⊗` | CIRCLE TIMES | `^` |
| `027` | `↔` | DOUBLE ARROW | `<->` |
| `030` | `_` | UNDERSCORE | `_` |
| `031` | `→` | RIGHT ARROW | `->` |
| `032` | `~` | TILDE | `~` |
| `033` | `≠` | NOT EQUAL | `!=` |
| `034` | `≤` | LESS OR EQUAL | `<=` |
| `035` | `≥` | GREATER OR EQUAL | `>=` |
| `036` | `≡` | EQUIVALENCE | `==` |
| `037` | `∨` | LOGICAL OR | `|` |
| `136` | `↑` | UP ARROW | `^` |
| `137` | `←` | LEFT ARROW (ASSIGN) | `:=` |
| `175` | `◊` | ALTMODE (ESC) | `$` |

---

## 4. `E` — Stanford AI Lab Display-Oriented Page Editor (`AIM-205`)

Invoke `E` with `E <file>`, `ET <file>`, or `EDIT <file>` (default extension: `.TXT`). `E` organizes text into **pages** separated by ASCII form-feeds (`\f`), displaying a status bar above each page:

```text
PAGE 1 OF 2  LINE 1/1  FILE: NOTES.TXT[1,STU]
>   1: Welcome to SAIL / WAITS 9.18!
E*
```

### `E*` Command Reference

| Command | SAIL Bucky Chord | Action |
|---|---|---|
| `P` | `αP` | Print the current page with line numbers and `>` cursor |
| `L [a [b]]` | — | List line `a` or lines `a..b` on the current page |
| `I [line]` | — | Insert lines before `line` (or current line); end with `.` on its own line |
| `A` | — | Append lines to the end of the current page |
| `D [a [b]]` | `αD` | Delete current line, line `a`, or range `a..b` |
| `F <text>` | `αF` | Search forward across pages (wrapping around) for `<text>` |
| `S [line] /old/new/` | — | Substitute `old` with `new` on `line` or all lines of current page |
| `N` | `αN` | Advance to next page |
| `B` | `αB` | Move back to previous page |
| `G <page>` | — | Jump directly to page `<page>` |
| `M` | — | Split current page after the cursor line (insert form-feed page mark) |
| `W` | — | Write file to disk without exiting |
| `Q` / `EXIT` / `E` / `SAVE` | `εE` | Save changes (marking file `e_formatted`) and exit to WAITS |
| `Q!` | — | Quit immediately without saving changes |
| `?` / `H` | — | Show E command summary |

### Worked Example: Multi-Page File in `E`

```text
.E LABNOTE.TXT
[NEW FILE: LABNOTE.TXT[1,STU]]
PAGE 1 OF 1  LINE 1/0  FILE: LABNOTE.TXT[1,STU]
  <EMPTY PAGE>
E* I 1
Insert before line 1 (enter '.' alone or EOF to finish):
   1+ Page 1: SAIL Data Disc & E Editor notes.
   2+ .
[1 line(s) inserted]
E* M
[PAGE MARK INSERTED — NOW ON PAGE 2]
E* I 1
Insert before line 1 (enter '.' alone or EOF to finish):
   1+ Page 2: Chowning FM synthesis ratio c:m = 1:1.414.
   2+ .
[1 line(s) inserted]
E* Q
WRITTEN: LABNOTE.TXT[1,STU]
```

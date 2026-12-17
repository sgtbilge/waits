# `BALLOTS` Stanford Library Gateway & Classic SAIL Demos

---

## 1. `BALLOTS` — Stanford IBM 360/67 Campus Gateway (`waits/ballots.py`)

Historically, Stanford's **BALLOTS** (*Bibliographic Automation of Large Library Operations using a Time-Sharing System*, later RLIN) ran on Pine Hall's **IBM System/360 Model 67** under `ORVYL` and `WYLBUR`—not on SAIL's PDP-10. This emulator preserves that hardware boundary honestly: typing `BALLOTS`, `LIBRARY`, `RLIN`, or `TELNET BALLOTS` opens a simulated network gateway crossing from `SU-AI` to the 360/67.

### `BALLOTS>` Commands

| Command | Description |
|---|---|
| `FIN[D] <query>` | Search catalog; supports field prefixes (`PN` personal name, `TW` title word, `SU` subject, `CALL` call number), Boolean `AND` / `OR` / `NOT`, `#` / `$` suffix truncation, and set reuse (`S1 AND S2`, `S1 OR S2`) |
| `DIS[PLAY] [FULL\|MARC\|BRIEF] [n\|ALL]` | Display record `n` (or `ALL`) in brief, full holding, or MARC21 tagged format |
| `SHOW` | List numbered search sets (`S1`, `S2`, ...) |
| `SET YEAR <YYYY\|ALL>` | Filter maximum publication year (defaults to `1982`) |
| `LIVE ON` / `LIVE OFF` | Toggle live read-only querying of Stanford Libraries SearchWorks (`searchworks.stanford.edu/catalog.json`) |
| `BYE` / `QUIT` | Close the 360/67 gateway and return to `SU-AI` |

### Offline 1979 Snapshot & Live SearchWorks Bridge

- **Offline Catalog (25 curated records):** Covers Green Library, Braun Music Library, Polya Math-CS, Terman Engineering, and Special Collections—including Chowning's `STAN-M-1`, Leland Smith's `STAN-M-3`, Samson Box `STAN-M-5`, SAIL `AIM-84`/`AIM-179`/`AIM-205`/`AIM-289`, Colby's *Artificial Paranoia*, Knuth's *TAOCP* & *TeX*, Kemeny & Kurtz's *BASIC Programming*, Appleton's *Development and Practice of Electronic Music*, and Stanford Special Collections `SC1107` (*Max V. Mathews papers*).
- **Live Bridge (`LIVE ON` or `--live-catalog`):** Queries `https://searchworks.stanford.edu/catalog.json`, supporting both Blacklight JSON:API and Solr `response.docs` payloads and falling back cleanly to the offline catalog if offline.

### Example `BALLOTS` Session

```text
.BALLOTS
CONNECTING FROM SU-AI (PDP-10) -> PINE HALL IBM 360/67 (ORVYL/WYLBUR)...
STANFORD UNIVERSITY LIBRARIES — BALLOTS ONLINE CATALOG (LOCAL 1979 SNAPSHOT, YEAR <= 1982)
BALLOTS> FIN PN CHOWNING
SET S1 — 1 RECORD(S):
   1. Chowning, John M. — The Synthesis of Complex Audio Spectra by Means of Frequency Modulation (1973) [ML3807 .C56 1973]
BALLOTS> DIS MARC 1
MARC RECORD CSt-0003 (BALLOTS 1979 (STANFORD 360/67)):
  001  CSt-0003
  040  $a CSt $c CSt
  050  $a ML3807 .C56 1973
  100  $a Chowning, John M.
  245  $a The Synthesis of Complex Audio Spectra by Means of Frequency Modulation
  260  $a Stanford, Calif. : Dept. of Music / CCRMA, STAN-M-1, 1973
  852  $b BRAUN MUSIC $c CCRMA REPORTS $h STAN-M-1 $z AVAILABLE
BALLOTS> BYE
```

---

## 2. Classic SAIL Demos (`waits/demos.py`)

### `PARRY` — Kenneth Colby's 1972 Psychiatric Simulation

Models internal `FEAR`, `ANGER`, and `MISTRUST` affect counters (`0..20`) that evolve across the interview based on topics (Mafia, Bay Meadows bookies/racetracks, police, hospitals/doctors, ELIZA/SAIL, or reassuring phrases).
- Type `STATUS` at `INTERVIEWER>` to inspect `[PARRY AFFECT STATE: FEAR=... ANGER=... MISTRUST=...]`.
- Type `BYE` to exit.

### `ADVENT` — Don Woods's 1977 SAIL Colossal Cave Adventure (Compact Edition)

Includes 12 interconnected classic rooms (`ROAD`, `BUILDING`, `VALLEY`, `SLIT`, `GRATE`, `COBBLE`, `DEBRIS`, `BIRD`, `MISTS`, `KING`, `Y2`, `VAULT`), items (`LAMP`, `KEYS`, `CAGE`, `ROD`, `BIRD`, `GOLD`, `DIAMONDS`), and magic teleport words `XYZZY` and `PLUGH`.
- Commands: `LOOK`, `N`/`S`/`E`/`W`/`U`/`D`/`IN`/`OUT`, `GET <item>`, `DROP <item>`, `UNLOCK GRATE`, `LIGHT LAMP`, `INVENTORY` (`I`), `SCORE` (up to 155 points), `QUIT`.

### `SPACEW` — Turn-Based ASCII Vector Spacewar!

Pilot `Needle` (`N`) against AI `Wedge` (`W`) orbiting a central gravity star (`*`).
- Single-key or chained commands at `SPACEWAR>`: `L` (left), `R` (right), `T` (thrust), `F` (fire torpedo), `H` (hyperspace), `S` (coast), `Q` (quit).

### `LIFE` — Conway's Game of Life (Data Disc Grid)

Toroidal `26x13` Data Disc cellular automaton.
- Commands at `LIFE>`: `STEP [n]`, `LOAD <GLIDER|RPENTOMINO|BLINKER|ACORN|PULSAR>`, `CLEAR`, `QUIT`.

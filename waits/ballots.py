"""BALLOTS — Stanford University Libraries Online Catalog Gateway (IBM 360/67).

Models the campus gateway from SAIL's PDP-10 (SU-AI) across Pine Hall's
IBM System/360 Model 67 (ORVYL / WYLBUR) to BALLOTS (Bibliographic Automation
of Large Library Operations using a Time-Sharing System, later RLIN).

Includes:
- Curated offline pre-1982 Stanford catalog covering Green Library, Terman
  Engineering, Polya CS, Braun Music, Special Collections (SC1107 Max Mathews
  papers), SAIL AIM memos, and CCRMA STAN-M technical reports.
- Optional LIVE bridge (`LIVE ON` or `--live-catalog`) to Stanford Libraries'
  public SearchWorks Blacklight JSON endpoint (`searchworks.stanford.edu`).
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from waits.tty import Terminal, WAITSInterrupt

SEARCHWORKS_JSON_URL = "https://searchworks.stanford.edu/catalog.json"


@dataclass
class StanfordHolding:
    library: str
    location: str
    call_number: str
    status: str = "AVAILABLE"


@dataclass
class BallotsRecord:
    rec_id: str
    author: str
    title: str
    imprint: str
    year: int
    call_number: str
    holdings: List[StanfordHolding] = field(default_factory=list)
    subjects: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    source: str = "BALLOTS 1979 (STANFORD 360/67)"

    def to_marc_fields(self) -> List[Tuple[str, str]]:
        fields: List[Tuple[str, str]] = [
            ("001", self.rec_id),
            ("040", "$a CSt $c CSt"),
        ]
        if self.call_number:
            fields.append(("050", f"$a {self.call_number}"))
        if self.author:
            fields.append(("100", f"$a {self.author}"))
        fields.append(("245", f"$a {self.title}"))
        if self.imprint:
            fields.append(("260", f"$a {self.imprint}"))
        for n in self.notes:
            fields.append(("500", f"$a {n}"))
        for s in self.subjects:
            fields.append(("650", f"$a {s}"))
        for h in self.holdings:
            fields.append(
                ("852", f"$b {h.library} $c {h.location} $h {h.call_number} $z {h.status}")
            )
        return fields


OFFLINE_STANFORD_CATALOG: List[BallotsRecord] = [
    BallotsRecord(
        "CSt-0001",
        "Mathews, Max V.",
        "The Technology of Computer Music",
        "Cambridge, Mass. : M.I.T. Press, 1969",
        1969,
        "ML1092 .M38",
        [StanfordHolding("BRAUN MUSIC", "STACKS", "ML1092 .M38")],
        ["Computer music", "MUSIC V", "Digital sound synthesis"],
    ),
    BallotsRecord(
        "CSt-0002",
        "Mathews, Max V.",
        "Max V. Mathews papers, 1953-2011 (Archival Collection SC1107)",
        "Stanford, Calif. : Stanford University Special Collections",
        1979,
        "SC1107",
        [StanfordHolding("GREEN SPEC COLL", "MANUSCRIPTS", "SC1107", "ARCHIVAL / PENDING")],
        ["Computer music", "Bell Laboratories", "CCRMA", "Radio Baton"],
        ["20.5 linear feet; computer media listed as closed pending processing."],
    ),
    BallotsRecord(
        "CSt-0003",
        "Chowning, John M.",
        "The Synthesis of Complex Audio Spectra by Means of Frequency Modulation",
        "Stanford, Calif. : Dept. of Music / CCRMA, STAN-M-1, 1973",
        1973,
        "ML3807 .C56 1973",
        [StanfordHolding("BRAUN MUSIC", "CCRMA REPORTS", "STAN-M-1")],
        ["FM synthesis", "Computer music", "Bessel functions", "CCRMA"],
    ),
    BallotsRecord(
        "CSt-0004",
        "Smith, Leland C.",
        "SCORE : A Musician's Approach to Computer Music",
        "Stanford, Calif. : CCRMA, STAN-M-3, 1972",
        1972,
        "STAN-M-3",
        [StanfordHolding("BRAUN MUSIC", "CCRMA REPORTS", "STAN-M-3")],
        ["SCORE", "Computer music", "MUS10", "Music notation"],
    ),
    BallotsRecord(
        "CSt-0005",
        "Loy, Gareth & Samson, Peter R.",
        "The Systems Concepts Digital Synthesizer (Samson Box) Architecture",
        "Stanford, Calif. : CCRMA, STAN-M-5, 1977",
        1977,
        "STAN-M-5",
        [StanfordHolding("TERMAN ENG", "CCRMA REPORTS", "STAN-M-5")],
        ["Samson Box", "Digital synthesizer", "CCRMA", "WAITS"],
    ),
    BallotsRecord(
        "CSt-0006",
        "McCarthy, John; Abrahams, Paul W.; Edwards, Daniel J.; Hart, Timothy P.; Levin, Michael I.",
        "LISP 1.5 Programmer's Manual",
        "Cambridge, Mass. : M.I.T. Press, 1962",
        1962,
        "QA76.5 .M116",
        [StanfordHolding("POLYA MATH-CS", "STACKS", "QA76.5 .M116")],
        ["LISP (Computer program language)", "Artificial intelligence"],
    ),
    BallotsRecord(
        "CSt-0007",
        "McCarthy, John",
        "Reminiscences on the History of Time-Sharing & Stanford PDP-1 Project",
        "Stanford, Calif. : Stanford Artificial Intelligence Laboratory",
        1982,
        "QA76.53 .M33",
        [StanfordHolding("POLYA MATH-CS", "SAIL ARCHIVE", "QA76.53 .M33")],
        ["Time-sharing computer systems", "PDP-1", "SAIL", "WAITS"],
    ),
    BallotsRecord(
        "CSt-0008",
        "Swinehart, Daniel C. & Sproull, Robert F.",
        "SAIL (Stanford Artificial Intelligence Language) — Memo AIM-84",
        "Stanford, Calif. : Stanford AI Project, 1969",
        1969,
        "AIM-84",
        [StanfordHolding("POLYA MATH-CS", "AI MEMOS", "AIM-84")],
        ["SAIL (Computer program language)", "LEAP", "ALGOL"],
    ),
    BallotsRecord(
        "CSt-0009",
        "Reiser, John F., ed.",
        "SAIL User Manual — Memo AIM-289",
        "Stanford, Calif. : Stanford AI Laboratory, Aug 1976",
        1976,
        "AIM-289",
        [StanfordHolding("POLYA MATH-CS", "AI MEMOS", "AIM-289")],
        ["SAIL (Computer program language)", "WAITS", "LEAP"],
    ),
    BallotsRecord(
        "CSt-0010",
        "Wright, Frank & Samuel, Arthur L.",
        "E — A Display-Oriented Text Editor (AIM-205)",
        "Stanford, Calif. : Stanford AI Laboratory, 1973",
        1973,
        "AIM-205",
        [StanfordHolding("POLYA MATH-CS", "AI MEMOS", "AIM-205")],
        ["Text editors", "E editor", "Data Disc", "WAITS"],
    ),
    BallotsRecord(
        "CSt-0011",
        "Tesler, Larry",
        "PUB: The Document Compiler (SAIL Operating Note)",
        "Stanford, Calif. : Stanford AI Laboratory, 1972",
        1972,
        "SAILON-70",
        [StanfordHolding("POLYA MATH-CS", "SAILONS", "SAILON-70")],
        ["Document formatting", "PUB", "Text processing"],
    ),
    BallotsRecord(
        "CSt-0012",
        "Colby, Kenneth Mark",
        "Artificial Paranoia: A Computer Simulation of Paranoid Processes (PARRY)",
        "New York : Pergamon Press, 1975",
        1975,
        "RC520 .C64",
        [StanfordHolding("GREEN LIBRARY", "STACKS", "RC520 .C64")],
        ["PARRY", "Natural language processing", "Psychiatry", "SAIL"],
    ),
    BallotsRecord(
        "CSt-0013",
        "Knuth, Donald Ervin",
        "The Art of Computer Programming. Vol. 1: Fundamental Algorithms",
        "Reading, Mass. : Addison-Wesley, 1968",
        1968,
        "QA76.5 .K57 V.1",
        [StanfordHolding("POLYA MATH-CS", "RESERVE", "QA76.5 .K57 V.1")],
        ["Computer algorithms", "MIX", "Computer programming"],
    ),
    BallotsRecord(
        "CSt-0014",
        "Knuth, Donald Ervin",
        "TAU EPSILON CHI (TeX), a System for Technical Text",
        "Stanford, Calif. : Stanford Computer Science Dept., STAN-CS-78-675",
        1978,
        "STAN-CS-78-675",
        [StanfordHolding("POLYA MATH-CS", "CS REPORTS", "STAN-CS-78-675")],
        ["TeX", "Computerized typesetting", "SAIL"],
    ),
    BallotsRecord(
        "CSt-0015",
        "Stanford Center for Information Processing",
        "BALLOTS: Bibliographic Automation of Large Library Operations",
        "Stanford, Calif. : Stanford University Libraries, 1972",
        1972,
        "Z678.9 .B25",
        [StanfordHolding("GREEN LIBRARY", "REFERENCE", "Z678.9 .B25")],
        ["BALLOTS", "ORVYL", "WYLBUR", "Library automation", "IBM 360/67"],
    ),
    BallotsRecord(
        "CSt-0016",
        "Fajman, Roger & Borgelt, John",
        "WYLBUR: An Interactive Text Editing and Remote Job Entry System",
        "Communications of the ACM, Vol. 16, No. 5, May 1973",
        1973,
        "QA76 .A772",
        [StanfordHolding("POLYA MATH-CS", "PERIODICALS", "QA76 .A772")],
        ["WYLBUR", "ORVYL", "IBM 360/67", "Time-sharing"],
    ),
    BallotsRecord(
        "CSt-0017",
        "Appleton, Jon H. & Perera, Ronald C.",
        "The Development and Practice of Electronic Music",
        "Englewood Cliffs, N.J. : Prentice-Hall, 1975",
        1975,
        "ML1092 .A66",
        [StanfordHolding("BRAUN MUSIC", "STACKS", "ML1092 .A66")],
        ["Electronic music", "Dartmouth Digital Synthesizer", "Computer music"],
    ),
    BallotsRecord(
        "CSt-0018",
        "Kemeny, John G. & Kurtz, Thomas E.",
        "BASIC Programming",
        "New York : Wiley, 1971",
        1971,
        "QA76.5 .K378",
        [StanfordHolding("POLYA MATH-CS", "STACKS", "QA76.5 .K378")],
        ["BASIC (Computer program language)", "DTSS", "Time-sharing"],
    ),
    BallotsRecord(
        "CSt-0019",
        "Moorer, James A.",
        "Signal Processing Aspects of Computer Music: A Survey",
        "Stanford, Calif. : CCRMA, STAN-M-4, 1977",
        1977,
        "STAN-M-4",
        [StanfordHolding("BRAUN MUSIC", "CCRMA REPORTS", "STAN-M-4")],
        ["Signal processing", "Digital audio", "CCRMA"],
    ),
    BallotsRecord(
        "CSt-0020",
        "Winograd, Terry",
        "Understanding Natural Language (SHRDLU)",
        "New York : Academic Press, 1972",
        1972,
        "Q335 .W56",
        [StanfordHolding("GREEN LIBRARY", "STACKS", "Q335 .W56")],
        ["Artificial intelligence", "Natural language processing", "LISP"],
    ),
    BallotsRecord(
        "CSt-0021",
        "Feigenbaum, Edward A. & Feldman, Julian",
        "Computers and Thought",
        "New York : McGraw-Hill, 1963",
        1963,
        "Q335.5 .F4",
        [StanfordHolding("GREEN LIBRARY", "STACKS", "Q335.5 .F4")],
        ["Artificial intelligence", "Heuristic programming"],
    ),
    BallotsRecord(
        "CSt-0022",
        "Baumgart, Bruce G.",
        "Winged Edge Polyhedron Representation (AIM-179)",
        "Stanford, Calif. : Stanford AI Laboratory, 1972",
        1972,
        "AIM-179",
        [StanfordHolding("POLYA MATH-CS", "AI MEMOS", "AIM-179")],
        ["Computer graphics", "Geometric modeling", "SAIL"],
    ),
    BallotsRecord(
        "CSt-0023",
        "Crowther, William & Woods, Donald R.",
        "Colossal Cave Adventure (SAIL PDP-10 Edition)",
        "Stanford, Calif. : SAIL Archive, 1977",
        1977,
        "GV1469.2 .C76",
        [StanfordHolding("POLYA MATH-CS", "SAIL ARCHIVE", "GV1469.2 .C76")],
        ["Adventure games", "SAIL", "WAITS"],
    ),
    BallotsRecord(
        "CSt-0024",
        "Smith, Julius O.",
        "Introduction to Digital Filter Theory (CCRMA)",
        "Stanford, Calif. : CCRMA, STAN-M-20, 1982",
        1982,
        "STAN-M-20",
        [StanfordHolding("TERMAN ENG", "CCRMA REPORTS", "STAN-M-20")],
        ["Digital filters", "Computer music", "CCRMA"],
    ),
    BallotsRecord(
        "CSt-0025",
        "Earnest, Lester D.",
        "The First Ten Years of AI at Stanford (SAIL History)",
        "Stanford, Calif. : Stanford AI Laboratory, 1974",
        1974,
        "Q335 .E27",
        [StanfordHolding("POLYA MATH-CS", "SAIL ARCHIVE", "Q335 .E27")],
        ["SAIL", "WAITS", "Prancing Pony", "Stanford University"],
    ),
]


def _default_http_get(url: str, timeout: float = 8.0) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "WAITS-Emulator/0.1 (Stanford BALLOTS historical gateway)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_searchworks_json(
    payload: bytes | str,
    *,
    max_year: Optional[int] = 1982,
) -> List[BallotsRecord]:
    """Parse Stanford SearchWorks catalog.json (Blacklight JSON:API or Solr format)."""
    if isinstance(payload, bytes):
        text = payload.decode("utf-8", errors="replace")
    else:
        text = payload
    data = json.loads(text)
    records: List[BallotsRecord] = []

    # Blacklight 7/8 JSON:API format: {"data": [{"id": ..., "attributes": {...}}]}
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        for item in data["data"]:
            rec_id = str(item.get("id", "SW-0"))
            attrs = item.get("attributes", {})
            title = _extract_str(attrs.get("title_display") or attrs.get("title") or "Untitled")
            author = _extract_str(attrs.get("author_person_display") or attrs.get("author") or "")
            imprint = _extract_str(attrs.get("imprint_display") or attrs.get("pub_date") or "")
            year = _extract_year(attrs.get("pub_year") or attrs.get("pub_date") or imprint)
            if max_year is not None and year > 0 and year > max_year:
                continue
            call_no = _extract_str(attrs.get("callnum_search") or attrs.get("call_number") or "STANFORD")
            lib_name = _extract_str(attrs.get("building_facet") or "GREEN LIBRARY").upper()
            records.append(
                BallotsRecord(
                    rec_id=f"SW-{rec_id}",
                    author=author,
                    title=title,
                    imprint=imprint,
                    year=year,
                    call_number=call_no,
                    holdings=[StanfordHolding(lib_name, "STACKS", call_no)],
                    source="SEARCHWORKS LIVE (STANFORD)",
                )
            )
        return records

    # Older Blacklight / Solr format: {"response": {"docs": [...]}}
    docs = data.get("response", {}).get("docs", []) if isinstance(data, dict) else []
    for doc in docs:
        rec_id = str(doc.get("id", "SW-0"))
        title = _extract_str(doc.get("title_display") or doc.get("title_245a_display") or "Untitled")
        author = _extract_str(doc.get("author_person_display") or doc.get("author_1xx_search") or "")
        imprint = _extract_str(doc.get("imprint_display") or doc.get("pub_year_isi") or "")
        year = _extract_year(doc.get("pub_year_isi") or doc.get("pub_year_tisim") or imprint)
        if max_year is not None and year > 0 and year > max_year:
            continue
        call_no = _extract_str(doc.get("callnum_display") or "STANFORD")
        lib_name = _extract_str(doc.get("building_facet") or "GREEN LIBRARY").upper()
        records.append(
            BallotsRecord(
                rec_id=f"SW-{rec_id}",
                author=author,
                title=title,
                imprint=imprint,
                year=year,
                call_number=call_no,
                holdings=[StanfordHolding(lib_name, "STACKS", call_no)],
                source="SEARCHWORKS LIVE (STANFORD)",
            )
        )
    return records


def _extract_str(val: Any) -> str:
    if isinstance(val, dict):
        if "attributes" in val and isinstance(val["attributes"], dict):
            return _extract_str(val["attributes"].get("value", ""))
        if "value" in val:
            return str(val["value"])
        return str(val)
    if isinstance(val, list):
        for item in val:
            s = _extract_str(item)
            if s:
                return s
        return ""
    return str(val or "").strip()


def _extract_year(val: Any) -> int:
    s = _extract_str(val)
    m = re.search(r"(1[4-9]\d{2}|20[0-2]\d)", s)
    return int(m.group(1)) if m else 0


def query_searchworks_live(
    query: str,
    *,
    max_year: Optional[int] = 1982,
    http_fetcher: Optional[Callable[[str], bytes]] = None,
) -> List[BallotsRecord]:
    fetcher = http_fetcher or _default_http_get
    params = urllib.parse.urlencode({"q": query, "per_page": 20})
    url = f"{SEARCHWORKS_JSON_URL}?{params}"
    raw = fetcher(url)
    return parse_searchworks_json(raw, max_year=max_year)


class BallotsSession:
    """Interactive BALLOTS (IBM 360/67 ORVYL/WYLBUR) library catalog gateway."""

    def __init__(
        self,
        term: Terminal,
        *,
        live: bool = False,
        max_year: Optional[int] = 1982,
        http_fetcher: Optional[Callable[[str], bytes]] = None,
    ) -> None:
        self.term = term
        self.live = live
        self.max_year = max_year
        self.http_fetcher = http_fetcher
        self.sets: List[List[BallotsRecord]] = []

    def _term_matches(self, rec: BallotsRecord, field_code: str, token: str) -> bool:
        tok = token.strip()
        prefix = tok.endswith(("#", "$"))
        needle = tok.rstrip("#$").lower()
        if not needle:
            return True

        if field_code == "PN":
            hay = rec.author.lower()
        elif field_code == "TW":
            hay = rec.title.lower()
        elif field_code == "SU":
            hay = " ".join(rec.subjects).lower()
        elif field_code == "CALL":
            hay = (rec.call_number + " " + " ".join(h.call_number for h in rec.holdings)).lower()
        else:
            hay = " ".join(
                [
                    rec.author,
                    rec.title,
                    rec.imprint,
                    rec.call_number,
                    " ".join(rec.subjects),
                    " ".join(rec.notes),
                ]
            ).lower()

        if prefix:
            return any(w.startswith(needle) for w in re.split(r"[^a-z0-9.-]+", hay))
        return needle in hay

    def _eval_offline_query(self, expr: str) -> List[BallotsRecord]:
        tokens = expr.strip().split()
        if not tokens:
            return []

        pool = [
            r for r in OFFLINE_STANFORD_CATALOG
            if self.max_year is None or r.year == 0 or r.year <= self.max_year
        ]

        # Split by Boolean OR first, then AND / NOT
        or_groups: List[List[str]] = [[]]
        for tok in tokens:
            if tok.upper() == "OR":
                or_groups.append([])
            else:
                or_groups[-1].append(tok)

        matched_ids: set[str] = set()
        results: List[BallotsRecord] = []

        for grp in or_groups:
            if not grp:
                continue
            current_set: Optional[List[BallotsRecord]] = None
            negate = False
            pending_field = "ALL"
            for tok in grp:
                up = tok.upper()
                if up == "AND":
                    continue
                if up == "NOT":
                    negate = True
                    continue
                if up in ("PN", "TW", "SU", "CALL"):
                    pending_field = up
                    continue
                if re.fullmatch(r"S\d+", up):
                    idx = int(up[1:]) - 1
                    sub = self.sets[idx] if 0 <= idx < len(self.sets) else []
                    sub_ids = {r.rec_id for r in sub}
                    cand = [r for r in pool if (r.rec_id not in sub_ids if negate else r.rec_id in sub_ids)]
                else:
                    cand = [
                        r for r in pool
                        if (not self._term_matches(r, pending_field, tok) if negate else self._term_matches(r, pending_field, tok))
                    ]
                    pending_field = "ALL"
                negate = False
                if current_set is None:
                    current_set = cand
                else:
                    allowed = {r.rec_id for r in cand}
                    current_set = [r for r in current_set if r.rec_id in allowed]
            for r in current_set or []:
                if r.rec_id not in matched_ids:
                    matched_ids.add(r.rec_id)
                    results.append(r)
        return results

    def search(self, query: str) -> List[BallotsRecord]:
        clean = query.strip()
        if not clean:
            return []
        if self.live and not re.search(r"\bS\d+\b", clean.upper()):
            try:
                stripped_q = re.sub(r"\b(PN|TW|SU|CALL)\b", "", clean, flags=re.IGNORECASE).strip()
                recs = query_searchworks_live(
                    stripped_q or clean,
                    max_year=self.max_year,
                    http_fetcher=self.http_fetcher,
                )
                self.sets.append(recs)
                return recs
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                self.term.writeline(f"[LIVE SEARCHWORKS UNAVAILABLE: {exc} — USING LOCAL 1979 CATALOG]")
        recs = self._eval_offline_query(clean)
        self.sets.append(recs)
        return recs

    def format_brief(self, recs: Sequence[BallotsRecord], limit: int = 12) -> str:
        if not recs:
            return "NO MATCHING RECORDS IN BALLOTS."
        lines = [f"SET S{len(self.sets)} — {len(recs)} RECORD(S):"]
        for i, r in enumerate(recs[:limit], start=1):
            yr = f"({r.year})" if r.year else ""
            lines.append(
                f"  {i:2d}. {r.author or 'Anonymous'} — {r.title} {yr} [{r.call_number}]"
            )
        if len(recs) > limit:
            lines.append(f"  ... ({len(recs) - limit} more; use DISPLAY <n>)")
        return "\n".join(lines)

    def format_full(self, rec: BallotsRecord) -> str:
        lines = [
            f"ID      : {rec.rec_id}  ({rec.source})",
            f"AUTHOR  : {rec.author or '(none)'}",
            f"TITLE   : {rec.title}",
            f"IMPRINT : {rec.imprint}",
            f"CALL NO.: {rec.call_number}",
        ]
        if rec.subjects:
            lines.append(f"SUBJECTS: {'; '.join(rec.subjects)}")
        for n in rec.notes:
            lines.append(f"NOTE    : {n}")
        for h in rec.holdings:
            lines.append(
                f"HOLDING : {h.library} / {h.location} — {h.call_number} ({h.status})"
            )
        return "\n".join(lines)

    def format_marc(self, rec: BallotsRecord) -> str:
        lines = [f"MARC RECORD {rec.rec_id} ({rec.source}):"]
        for tag, val in rec.to_marc_fields():
            lines.append(f"  {tag}  {val}")
        return "\n".join(lines)

    def run(self) -> None:
        mode = "LIVE SEARCHWORKS" if self.live else "LOCAL 1979 SNAPSHOT"
        yr = str(self.max_year) if self.max_year else "ALL"
        self.term.writeline(
            "CONNECTING FROM SU-AI (PDP-10) -> PINE HALL IBM 360/67 (ORVYL/WYLBUR)...\n"
            f"STANFORD UNIVERSITY LIBRARIES — BALLOTS ONLINE CATALOG ({mode}, YEAR <= {yr})\n"
            "Try: FIN PN CHOWNING | FIN SU COMPUTER MUSIC | FIN TW BALLOTS | DIS FULL 1 | HELP | BYE"
        )
        from waits.complete import make_ballots_completer

        ballots_completer = make_ballots_completer()
        while True:
            try:
                raw = self.term.readline("BALLOTS> ", completer=ballots_completer).strip()
            except EOFError:
                break
            except WAITSInterrupt:
                self.term.writeline("^C")
                continue
            if not raw:
                continue

            parts = raw.split()
            cmd = parts[0].upper()

            if cmd in ("BYE", "EXIT", "QUIT", "LOGOFF", "Q"):
                self.term.writeline("CLOSING CAMPUS GATEWAY TO IBM 360/67; RETURNING TO SU-AI.")
                break
            if cmd in ("HELP", "?"):
                self.term.writeline(
                    "BALLOTS COMMANDS:\n"
                    "  FIN[D] <query>        - Search PN (author), TW (title), SU (subject), CALL\n"
                    "                          Supports AND/OR/NOT, # truncation, S1 AND S2\n"
                    "  DIS[PLAY] [FULL|MARC] [n|ALL] - Display records from current result set\n"
                    "  SHOW                  - List saved search sets (S1, S2, ...)\n"
                    "  SET YEAR <YYYY|ALL>   - Filter maximum publication year\n"
                    "  LIVE ON | LIVE OFF    - Toggle live Stanford SearchWorks JSON gateway\n"
                    "  BYE                   - Return to WAITS monitor"
                )
            elif cmd in ("FIN", "FIND") and len(parts) >= 2:
                recs = self.search(" ".join(parts[1:]))
                self.term.writeline(self.format_brief(recs))
            elif cmd in ("DIS", "DISPLAY"):
                if not self.sets or not self.sets[-1]:
                    self.term.writeline("No current result set. Run FIND first.")
                    continue
                cur = self.sets[-1]
                fmt = "BRIEF"
                idx_tok = None
                for p in parts[1:]:
                    up = p.upper()
                    if up in ("FULL", "LONG", "MARC", "BRIEF", "ALL"):
                        if up == "ALL":
                            idx_tok = "ALL"
                        else:
                            fmt = up
                    elif up.isdigit():
                        idx_tok = up
                if idx_tok == "ALL" or (idx_tok is None and fmt == "BRIEF"):
                    if fmt == "BRIEF":
                        self.term.writeline(self.format_brief(cur, limit=len(cur)))
                    else:
                        for r in cur:
                            self.term.writeline(
                                self.format_marc(r) if fmt == "MARC" else self.format_full(r)
                            )
                            self.term.writeline("")
                else:
                    n = int(idx_tok or "1")
                    if 1 <= n <= len(cur):
                        r = cur[n - 1]
                        self.term.writeline(
                            self.format_marc(r) if fmt == "MARC" else self.format_full(r)
                        )
                    else:
                        self.term.writeline(f"Record number must be 1..{len(cur)}")
            elif cmd == "SHOW":
                if not self.sets:
                    self.term.writeline("No search sets yet.")
                else:
                    for i, s in enumerate(self.sets, start=1):
                        self.term.writeline(f"  S{i}: {len(s)} record(s)")
            elif cmd == "LIVE" and len(parts) >= 2:
                self.live = parts[1].upper() == "ON"
                self.term.writeline(
                    f"BALLOTS MODE: {'LIVE STANFORD SEARCHWORKS' if self.live else 'LOCAL 1979 SNAPSHOT'}"
                )
            elif cmd == "SET" and len(parts) >= 3 and parts[1].upper() == "YEAR":
                if parts[2].upper() == "ALL":
                    self.max_year = None
                    self.term.writeline("YEAR FILTER: ALL")
                elif parts[2].isdigit():
                    self.max_year = int(parts[2])
                    self.term.writeline(f"YEAR FILTER: <= {self.max_year}")
                else:
                    self.term.writeline("Usage: SET YEAR <YYYY|ALL>")
            else:
                self.term.writeline(f"Unknown BALLOTS command: {raw!r} (type HELP)")

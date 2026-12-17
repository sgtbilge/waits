"""Classic SAIL / AI Lab Demos: PARRY, Don Woods ADVENT, Spacewar!, and Life."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from waits.complete import (
    make_advent_completer,
    make_life_completer,
    make_spacewar_completer,
)
from waits.tty import Terminal, WAITSInterrupt


# ---------------------------------------------------------------------------
# PARRY (Kenneth Mark Colby, Stanford AI Lab 1972)
# ---------------------------------------------------------------------------

def run_parry(term: Terminal) -> None:
    """Kenneth Colby's 1972 Stanford PARRY psychiatric simulation."""
    fear = 5
    anger = 3
    mistrust = 6
    turn = 0

    term.writeline(
        "PARRY — STANFORD PSYCHIATRIC SIMULATION (KENNETH M. COLBY, 1972)\n"
        "(Type your interview questions, STATUS for affect levels, or BYE to exit.)\n"
        "PARRY: Hello. Who are you? What do you want with me?"
    )

    while True:
        try:
            user = term.readline("INTERVIEWER> ").strip()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not user:
            continue
        low = user.lower()
        if low in ("bye", "quit", "exit", "goodbye"):
            term.writeline("PARRY: I have nothing more to say to you. Goodbye.")
            break
        if low == "status":
            term.writeline(
                f"[PARRY AFFECT STATE: FEAR={fear}/20  ANGER={anger}/20  MISTRUST={mistrust}/20]"
            )
            continue

        turn += 1
        if any(w in low for w in ("mafia", "mob", "gang", "racket", "syndicate")):
            fear = min(20, fear + 5)
            mistrust = min(20, mistrust + 3)
            reply = (
                "The Mafia is behind it! They have been watching me ever since "
                "that trouble with the bookies at Bay Meadows."
            )
        elif any(w in low for w in ("bookie", "horse", "track", "race", "bet", "gambl")):
            anger = min(20, anger + 4)
            fear = min(20, fear + 2)
            reply = (
                "That crooked bookie tried to cheat me out of my winnings! "
                "I knew the horses were fixed, and then he started threatening me."
            )
        elif any(w in low for w in ("police", "cop", "fbi", "wire", "bug", "spy")):
            fear = min(20, fear + 3)
            mistrust = min(20, mistrust + 4)
            reply = (
                "The cops don't do anything to protect a citizen. Half the time "
                "I think they are listening in on this terminal line."
            )
        elif any(w in low for w in ("doctor", "hospital", "psych", "crazy", "paranoid", "ill")):
            anger = min(20, anger + 5)
            mistrust = min(20, mistrust + 3)
            reply = (
                "There is nothing wrong with my mind! People keep locking me up "
                "in hospitals when they ought to be investigating the underworld."
            )
        elif any(w in low for w in ("eliza", "sail", "stanford", "computer", "program", "pdp")):
            mistrust = max(0, mistrust - 1)
            reply = (
                "Dr. Colby put me on this PDP-10 at Stanford, and people keep comparing "
                "me to that Boston doctor ELIZA. At least I know what's really going on."
            )
        elif any(w in low for w in ("calm", "help", "safe", "sorry", "understand", "friend")):
            fear = max(0, fear - 2)
            anger = max(0, anger - 2)
            mistrust = max(0, mistrust - 1)
            reply = (
                "Maybe you're trying to be fair, but it's hard to trust anyone around here."
            )
        elif "?" in low:
            mistrust = min(20, mistrust + 1)
            reply = (
                "Why are you asking me so many questions? Are you taking notes for someone?"
            )
        else:
            if anger >= 12:
                reply = "Stop trying to manipulate me! I know what people like you are after."
            elif fear >= 12:
                reply = "I'm not sure it's safe to keep talking on this line. They might trace it."
            else:
                defaults = [
                    "I was just trying to mind my own business before all this started.",
                    "Do you know anything about how the racetracks in California operate?",
                    "People think I exaggerate, but I've seen enough to be careful.",
                ]
                reply = defaults[turn % len(defaults)]

        term.writeline(f"PARRY: {reply}")


# ---------------------------------------------------------------------------
# Don Woods 1977 SAIL Colossal Cave Adventure (Compact Edition)
# ---------------------------------------------------------------------------

@dataclass
class Room:
    key: str
    title: str
    desc: str
    exits: Dict[str, str]
    dark: bool = False


ROOMS: Dict[str, Room] = {
    "ROAD": Room(
        "ROAD",
        "End of Road",
        "You are standing at the end of a road before a small brick building.\n"
        "Around you is a forest. A small stream flows out of the building and down a gully.",
        {"E": "BUILDING", "IN": "BUILDING", "S": "VALLEY", "W": "ROAD", "N": "ROAD"},
    ),
    "BUILDING": Room(
        "BUILDING",
        "Inside Building",
        "You are inside a building, a well house for a large spring.",
        {"W": "ROAD", "OUT": "ROAD"},
    ),
    "VALLEY": Room(
        "VALLEY",
        "In a Valley",
        "You are in a valley in the forest beside a stream tumbling along a rocky bed.",
        {"N": "ROAD", "S": "SLIT"},
    ),
    "SLIT": Room(
        "SLIT",
        "At Slit in Streambed",
        "At your feet all the water of the stream splashes into a 2-inch slit in the rock.",
        {"N": "VALLEY", "S": "GRATE"},
    ),
    "GRATE": Room(
        "GRATE",
        "Outside Grate",
        "You are in a 20-foot depression floored with bare dirt. Set into the dirt is\n"
        "a strong steel grate mounted in concrete.",
        {"N": "SLIT", "D": "COBBLE", "IN": "COBBLE"},
    ),
    "COBBLE": Room(
        "COBBLE",
        "Cobble Crawl",
        "You are crawling over cobbles in a low passage. There is a dim light at the\n"
        "east end of the passage.",
        {"U": "GRATE", "OUT": "GRATE", "W": "DEBRIS", "E": "GRATE"},
        dark=True,
    ),
    "DEBRIS": Room(
        "DEBRIS",
        "Debris Room",
        "You are in a debris room filled with stuff washed in from the surface.\n"
        "A low wide passage with cobbles becomes plugged with mud and debris here,\n"
        "but an awkward canyon leads upward and west. A note says: 'MAGIC WORD XYZZY'.",
        {"E": "COBBLE", "W": "BIRD"},
        dark=True,
    ),
    "BIRD": Room(
        "BIRD",
        "Bird Chamber",
        "You are in a splendid chamber thirty feet high. The walls are frozen rivers\n"
        "of orange stone. An awkward canyon and a good passage exit from east and west.",
        {"E": "DEBRIS", "W": "MISTS"},
        dark=True,
    ),
    "MISTS": Room(
        "MISTS",
        "Hall of Mists",
        "You are at one end of a vast hall stretching forward out of sight to the west.\n"
        "Wisps of white mist drift over a deep fissure. Steps lead down to the south.",
        {"E": "BIRD", "S": "KING", "W": "Y2"},
        dark=True,
    ),
    "KING": Room(
        "KING",
        "Hall of the Mountain King",
        "You are in the Hall of the Mountain King, with passages off in all directions.",
        {"N": "MISTS", "E": "VAULT"},
        dark=True,
    ),
    "Y2": Room(
        "Y2",
        "At Y2",
        "You are in a large room, with a passage to the east and a rock marked 'Y2'.\n"
        "A hollow voice whispers 'PLUGH'.",
        {"E": "MISTS"},
        dark=True,
    ),
    "VAULT": Room(
        "VAULT",
        "Treasure Vault",
        "You have discovered the hidden SAIL Treasure Vault gleaming with ancient relics!",
        {"W": "KING"},
        dark=True,
    ),
}


def run_advent(term: Terminal) -> None:
    """Don Woods's 1977 SAIL Colossal Cave Adventure (Compact Edition)."""
    loc = "ROAD"
    grate_unlocked = False
    lamp_lit = False
    inventory: Set[str] = set()
    room_items: Dict[str, Set[str]] = {
        "ROAD": set(),
        "BUILDING": {"LAMP", "KEYS"},
        "VALLEY": set(),
        "SLIT": set(),
        "GRATE": set(),
        "COBBLE": {"CAGE"},
        "DEBRIS": {"ROD"},
        "BIRD": {"BIRD"},
        "MISTS": {"GOLD"},
        "KING": set(),
        "Y2": set(),
        "VAULT": {"DIAMONDS"},
    }

    def describe() -> None:
        r = ROOMS[loc]
        if r.dark and not (lamp_lit and ("LAMP" in inventory or "LAMP" in room_items[loc])):
            term.writeline(
                "It is now pitch dark. If you proceed you will likely fall into a pit."
            )
            return
        term.writeline(f"{r.title}")
        term.writeline(r.desc)
        items = sorted(room_items[loc])
        if items:
            term.writeline("There is here: " + ", ".join(items))

    term.writeline(
        "COLOSSAL CAVE ADVENTURE (W. CROWTHER / D. WOODS, SAIL 1977)\n"
        "Type LOOK, N/S/E/W/U/D, GET <item>, DROP <item>, UNLOCK GRATE, LIGHT LAMP,\n"
        "INVENTORY, SCORE, XYZZY, PLUGH, or QUIT."
    )
    describe()

    dir_aliases = {
        "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
        "UP": "U", "DOWN": "D", "ENTER": "IN", "EXIT": "OUT",
    }

    advent_completer = make_advent_completer(
        lambda: ROOMS[loc].exits.keys(),
        lambda: room_items[loc],
        lambda: inventory,
    )
    while True:
        try:
            raw = term.readline("ADVENT> ", completer=advent_completer).strip()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not raw:
            continue
        parts = raw.upper().split()
        verb = dir_aliases.get(parts[0], parts[0])
        noun = parts[1] if len(parts) > 1 else ""

        if verb in ("QUIT", "Q", "BYE"):
            break
        if verb in ("HELP", "?"):
            term.writeline(
                "Commands: N, S, E, W, U, D, IN, OUT, LOOK, GET <item>, DROP <item>,\n"
                "  UNLOCK GRATE, LIGHT LAMP, INVENTORY (I), SCORE, XYZZY, PLUGH, QUIT"
            )
            continue
        if verb in ("LOOK", "L"):
            describe()
            continue
        if verb in ("INVENTORY", "INV", "I"):
            term.writeline(
                "You are carrying: " + (", ".join(sorted(inventory)) if inventory else "nothing.")
            )
            continue
        if verb == "SCORE":
            treasures = len(inventory & {"GOLD", "DIAMONDS"})
            pts = 35 + treasures * 50 + (20 if loc in ("MISTS", "KING", "VAULT") else 0)
            term.writeline(f"You have scored {pts} out of a possible 155 points.")
            continue
        if verb == "XYZZY":
            if loc in ("DEBRIS", "BUILDING"):
                loc = "BUILDING" if loc == "DEBRIS" else "DEBRIS"
                describe()
            else:
                term.writeline("Nothing happens.")
            continue
        if verb == "PLUGH":
            if loc in ("Y2", "BUILDING"):
                loc = "BUILDING" if loc == "Y2" else "Y2"
                describe()
            else:
                term.writeline("Nothing happens.")
            continue
        if verb == "GO" and noun:
            verb = dir_aliases.get(noun, noun)
        if verb in ("N", "S", "E", "W", "U", "D", "IN", "OUT"):
            r = ROOMS[loc]
            if verb not in r.exits:
                term.writeline("There is no way to go in that direction.")
                continue
            nxt = r.exits[verb]
            if loc == "GRATE" and nxt == "COBBLE" and not grate_unlocked:
                if "KEYS" in inventory:
                    grate_unlocked = True
                    term.writeline("(You unlock the steel grate with your brass keys.)")
                else:
                    term.writeline("The grate is locked and you don't have any keys.")
                    continue
            loc = nxt
            describe()
            continue
        if verb in ("GET", "TAKE"):
            if not noun:
                term.writeline("Get what?")
                continue
            if noun in room_items[loc]:
                room_items[loc].remove(noun)
                inventory.add(noun)
                term.writeline(f"OK, taken {noun}.")
            else:
                term.writeline(f"I see no {noun} here.")
            continue
        if verb == "DROP":
            if noun in inventory:
                inventory.remove(noun)
                room_items[loc].add(noun)
                term.writeline(f"Dropped {noun}.")
            else:
                term.writeline(f"You aren't carrying {noun}.")
            continue
        if verb in ("LIGHT", "ON"):
            if "LAMP" in inventory or "LAMP" in room_items[loc]:
                lamp_lit = True
                term.writeline("Your brass lantern is now lit.")
                describe()
            else:
                term.writeline("You have no lamp.")
            continue
        if verb == "UNLOCK":
            if loc == "GRATE" and "KEYS" in inventory:
                grate_unlocked = True
                term.writeline("The grate is now unlocked.")
            else:
                term.writeline("You can't unlock that.")
            continue
        term.writeline(f"I don't understand '{raw}'.")


# ---------------------------------------------------------------------------
# Spacewar! (PDP-1 / PDP-10 ASCII Vector Turn-Based Edition)
# ---------------------------------------------------------------------------

def run_spacewar(term: Terminal) -> None:
    """Turn-based Spacewar! around a central gravity star."""
    nx, ny, nvx, nvy, nang = -8.0, 0.0, 0.0, -0.5, 0.0
    wx, wy, wvx, wvy, wang = 8.0, 0.0, 0.0, 0.5, math.pi
    torpedoes: List[Tuple[float, float, float, float, str]] = []
    rng = random.Random(42)

    def draw() -> None:
        w, h = 39, 15
        grid = [[" " for _ in range(w)] for _ in range(h)]
        grid[h // 2][w // 2] = "*"  # Central star
        def plot(px: float, py: float, ch: str) -> None:
            gx = int(round((px + 12.0) / 24.0 * (w - 1)))
            gy = int(round((py + 8.0) / 16.0 * (h - 1)))
            if 0 <= gx < w and 0 <= gy < h:
                grid[gy][gx] = ch
        for tx, ty, _, _, _ in torpedoes:
            plot(tx, ty, ".")
        plot(nx, ny, "N")
        plot(wx, wy, "W")
        term.writeline("+" + "-" * w + "+")
        for row in grid:
            term.writeline("|" + "".join(row) + "|")
        term.writeline("+" + "-" * w + "+")

    term.writeline(
        "SPACEWAR! — STANFORD PDP-1 / PDP-10 VECTOR DISPLAY\n"
        "You pilot Needle (N) vs AI Wedge (W) around the central star (*).\n"
        "Commands: L(eft) R(ight) T(hrust) F(ire) H(yperspace) S(tep/coast) Q(uit)"
    )
    draw()

    spacewar_completer = make_spacewar_completer()
    while True:
        try:
            raw = term.readline("SPACEWAR> ", completer=spacewar_completer).strip().upper()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not raw:
            raw = "S"
        if raw in ("Q", "QUIT", "BYE"):
            break

        for ch in raw:
            if ch == "L":
                nang -= 0.4
            elif ch == "R":
                nang += 0.4
            elif ch == "T":
                nvx += 0.35 * math.cos(nang)
                nvy += 0.35 * math.sin(nang)
            elif ch == "F":
                torpedoes.append(
                    (nx + math.cos(nang), ny + math.sin(nang), nvx + 1.4 * math.cos(nang), nvy + 1.4 * math.sin(nang), "N")
                )
            elif ch == "H":
                nx = rng.uniform(-9.0, 9.0)
                ny = rng.uniform(-5.5, 5.5)
                nvx *= 0.3
                nvy *= 0.3

        # Gravity + AI Wedge steering
        for _ in range(1):
            r_n = max(1.2, math.hypot(nx, ny))
            nvx -= 0.4 * nx / (r_n ** 2)
            nvy -= 0.4 * ny / (r_n ** 2)
            nx = ((nx + nvx + 12.0) % 24.0) - 12.0
            ny = ((ny + nvy + 8.0) % 16.0) - 8.0

            # AI Wedge aims gently toward Needle
            wang = math.atan2(ny - wy, nx - wx)
            wvx += 0.12 * math.cos(wang)
            wvy += 0.12 * math.sin(wang)
            r_w = max(1.2, math.hypot(wx, wy))
            wvx -= 0.4 * wx / (r_w ** 2)
            wvy -= 0.4 * wy / (r_w ** 2)
            wx = ((wx + wvx + 12.0) % 24.0) - 12.0
            wy = ((wy + wvy + 8.0) % 16.0) - 8.0

            next_torps = []
            for tx, ty, tvx, tvy, owner in torpedoes:
                tx += tvx
                ty += tvy
                if -12.0 <= tx <= 12.0 and -8.0 <= ty <= 8.0:
                    if owner == "N" and math.hypot(tx - wx, ty - wy) < 1.2:
                        draw()
                        term.writeline("DIRECT HIT! NEEDLE DESTROYS WEDGE!")
                        return
                    next_torps.append((tx, ty, tvx, tvy, owner))
            torpedoes = next_torps

        if math.hypot(nx, ny) < 0.7:
            draw()
            term.writeline("NEEDLE FELL INTO THE CENTRAL STAR!")
            return
        draw()


# ---------------------------------------------------------------------------
# Conway's Game of Life (Data Disc Grid)
# ---------------------------------------------------------------------------

LIFE_PATTERNS: Dict[str, List[Tuple[int, int]]] = {
    "GLIDER": [(1, 2), (2, 3), (3, 1), (3, 2), (3, 3)],
    "RPENTOMINO": [(5, 11), (5, 12), (6, 10), (6, 11), (7, 11)],
    "BLINKER": [(6, 10), (6, 11), (6, 12)],
    "ACORN": [(6, 10), (7, 12), (8, 9), (8, 10), (8, 13), (8, 14), (8, 15)],
    "PULSAR": [
        (3, 8), (3, 9), (3, 10), (3, 14), (3, 15), (3, 16),
        (5, 6), (6, 6), (7, 6), (5, 11), (6, 11), (7, 11),
        (5, 13), (6, 13), (7, 13), (5, 18), (6, 18), (7, 18),
        (8, 8), (8, 9), (8, 10), (8, 14), (8, 15), (8, 16),
    ],
}


def run_life(term: Terminal) -> None:
    """Conway's Game of Life on a 26x13 SAIL Data Disc display."""
    w, h = 26, 13
    cells: Set[Tuple[int, int]] = set(LIFE_PATTERNS["GLIDER"])
    gen = 0

    def render() -> None:
        term.writeline(f"LIFE GEN {gen} ({len(cells)} LIVE CELLS):")
        term.writeline("+" + "-" * w + "+")
        for r in range(h):
            row = "".join("*" if (r, c) in cells else " " for c in range(w))
            term.writeline("|" + row + "|")
        term.writeline("+" + "-" * w + "+")

    def step_once() -> None:
        nonlocal cells, gen
        counts: Dict[Tuple[int, int], int] = {}
        for r, c in cells:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr = (r + dr) % h
                    nc = (c + dc) % w
                    counts[(nr, nc)] = counts.get((nr, nc), 0) + 1
        cells = {
            pos
            for pos, cnt in counts.items()
            if cnt == 3 or (cnt == 2 and pos in cells)
        }
        gen += 1

    term.writeline(
        "CONWAY'S GAME OF LIFE — SAIL DATA DISC\n"
        "Commands: STEP [n], LOAD <GLIDER|RPENTOMINO|BLINKER|ACORN|PULSAR>, CLEAR, QUIT"
    )
    render()

    life_completer = make_life_completer(LIFE_PATTERNS.keys())
    while True:
        try:
            raw = term.readline("LIFE> ", completer=life_completer).strip().upper()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not raw:
            raw = "STEP"
        parts = raw.split()
        cmd = parts[0]
        if cmd in ("QUIT", "Q", "BYE", "EXIT"):
            break
        if cmd == "STEP":
            n = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
            for _ in range(max(1, min(50, n))):
                step_once()
            render()
        elif cmd == "LOAD" and len(parts) >= 2:
            pat = parts[1]
            if pat in LIFE_PATTERNS:
                cells = set(LIFE_PATTERNS[pat])
                gen = 0
                render()
            else:
                term.writeline("Patterns: " + ", ".join(LIFE_PATTERNS))
        elif cmd == "CLEAR":
            cells.clear()
            gen = 0
            render()
        else:
            term.writeline("Commands: STEP [n], LOAD <pattern>, CLEAR, QUIT")

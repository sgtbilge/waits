#!/usr/bin/env python3
"""WAITS — Stanford AI Lab (SAIL) & CCRMA Time-Sharing System Emulator CLI.

Usage:
  python3 waits.py                 # Interactive WAITS monitor (login e.g. L [1,STU])
  python3 waits.py --demo          # Auto-login as [1,STU]
  python3 waits.py --ppn [MUS,JC]  # Auto-login as John Chowning [MUS,JC]
  python3 waits.py --tty --baud 110
"""

from __future__ import annotations

import argparse
import sys

from waits.fs import WAITSFileSystem
from waits.monitor import WAITSMonitor
from waits.tty import Terminal


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="waits",
        description="Stanford AI Lab (SAIL) WAITS 9.18 & CCRMA Emulator",
    )
    p.add_argument(
        "--data-dir",
        default=None,
        help="Directory for persistent WAITS disk storage (default: ~/.waits)",
    )
    p.add_argument(
        "--demo",
        action="store_true",
        help="Automatically log in as [1,STU]",
    )
    p.add_argument(
        "--ppn",
        default=None,
        help="Automatically log in with this [PRJ,PRG] PPN (e.g. [MUS,JC])",
    )
    p.add_argument(
        "--baud",
        type=int,
        default=0,
        help="Simulate terminal baud rate (e.g. 110, 300, 1200; 0 = instant)",
    )
    p.add_argument(
        "--tty",
        action="store_true",
        help="Uppercase-only Model 33 Teletype mode",
    )
    p.add_argument(
        "--no-wholine",
        action="store_true",
        help="Disable Data Disc status wholine above monitor prompts",
    )
    p.add_argument(
        "--ascii",
        action="store_true",
        help="Translate SAIL Unicode glyphs to ASCII fallbacks",
    )
    p.add_argument(
        "--live-catalog",
        action="store_true",
        help="Default BALLOTS library gateway to live Stanford SearchWorks",
    )
    p.add_argument(
        "--line",
        default="DD07",
        help="Terminal line ID shown in banner & wholine (default: DD07)",
    )
    p.add_argument(
        "--autocomplete",
        action="store_true",
        help="Enable bash-style Tab autocomplete (off by default)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    fs = WAITSFileSystem(data_dir=args.data_dir)
    term = Terminal(
        tty_uppercase=args.tty,
        baud=args.baud,
        line_name=args.line,
        use_sail_chars=not args.ascii,
        show_wholine=not args.no_wholine,
        autocomplete=args.autocomplete,
    )
    monitor = WAITSMonitor(fs=fs, term=term, live_catalog=args.live_catalog)
    auto_ppn = args.ppn or ("[1,STU]" if args.demo else None)
    try:
        monitor.run_session(auto_ppn=auto_ppn)
    except KeyboardInterrupt:
        print("\nKJOB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

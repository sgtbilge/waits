#!/usr/bin/env python3
"""Launch the cross-platform WAITS CRT / Data Disc Desktop Window App."""

from __future__ import annotations

import argparse
import signal
import sys
import threading

from waits.webapp import EmulatorBridge, WAITSAppServer, open_app_window


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="waits_app",
        description="SU-AI WAITS 9.18 & CCRMA CRT Desktop Window App",
    )
    p.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p.add_argument("--port", type=int, default=0, help="Bind port (0 = random free port)")
    p.add_argument("--data-dir", default=None, help="WAITS disk directory (default: ~/.waits)")
    p.add_argument("--no-demo", action="store_true", help="Do not auto-login [1,STU]")
    p.add_argument("--no-open", action="store_true", help="Do not open browser window automatically")
    p.add_argument("--pipe", action="store_true", help="Force pipe I/O instead of POSIX PTY")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    bridge = EmulatorBridge(data_dir=args.data_dir, force_pipe=args.pipe)
    bridge.start("waits", auto_demo=not args.no_demo)
    server = WAITSAppServer(bridge, host=args.host, port=args.port)
    port = server.server_address[1]
    url = f"http://{args.host}:{port}/"
    print(f"WAITS Terminal running at {url} (Ctrl-C to stop)")

    def _sig_handler(signum: int, frame: object) -> None:
        raise KeyboardInterrupt()

    signal.signal(signal.SIGINT, _sig_handler)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _sig_handler)

    if not args.no_open:
        threading.Timer(0.25, open_app_window, args=(url,)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down WAITS Terminal...")
    finally:
        server.shutdown_cleanly()
    return 0


if __name__ == "__main__":
    sys.exit(main())

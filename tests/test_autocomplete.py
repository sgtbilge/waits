"""Unit and PTY tests for WAITS Monitor & subsystem Tab autocomplete."""

from __future__ import annotations

import importlib.util
import io
import os
import pty
import select
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from waits.complete import (
    make_advent_completer,
    make_ballots_completer,
    make_conductor_completer,
    make_editor_completer,
    make_life_completer,
    make_lisp_completer,
    make_login_ppn_completer,
    make_monitor_completer,
    make_sail_completer,
    make_sambox_completer,
    make_score_completer,
    make_spacewar_completer,
)
from waits.fs import PPN, WAITSFileSystem
from waits.library import seed_default_library
from waits.lisp16 import Lisp16
from waits.monitor import WAITSMonitor
from waits.tty import Terminal

WAITS_ROOT = Path(__file__).resolve().parent.parent


def _load_cli_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read_until(fd: int, needle: str, timeout: float = 5.0) -> str:
    deadline = time.monotonic() + timeout
    chunks: list[bytes] = []
    while time.monotonic() < deadline:
        r, _, _ = select.select([fd], [], [], 0.1)
        if fd in r:
            try:
                data = os.read(fd, 4096)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
            text = b"".join(chunks).decode("utf-8", errors="ignore")
            if needle in text:
                return text
    return b"".join(chunks).decode("utf-8", errors="ignore")


class TestWAITSCompleters(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.fs = WAITSFileSystem(data_dir=self.tmp.name)
        seed_default_library(self.fs)
        self.term = Terminal(stdin=io.StringIO(), stdout=io.StringIO())
        self.monitor = WAITSMonitor(fs=self.fs, term=self.term)
        self.monitor._do_login("[1,STU]")
        self.comp = make_monitor_completer(self.monitor)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_cli_flags_default_off(self) -> None:
        waits_cli = _load_cli_module(WAITS_ROOT / "waits.py", "waits_cli_entry")
        self.assertFalse(waits_cli.build_parser().parse_args([]).autocomplete)
        self.assertTrue(waits_cli.build_parser().parse_args(["--autocomplete"]).autocomplete)
        self.assertFalse(self.term.autocomplete)

    def test_monitor_commands_and_arguments(self) -> None:
        res_cmd = self.comp("SYS")
        self.assertIsNotNone(res_cmd)
        assert res_cmd is not None
        self.assertEqual(res_cmd.matches, ["SYSTAT"])
        self.assertFalse(res_cmd.append_space)

        res_run = self.comp("R SAM")
        self.assertIsNotNone(res_run)
        assert res_run is not None
        self.assertEqual(res_run.matches, ["SAMBOX"])

        res_login = make_login_ppn_completer(self.fs)("1,JM")
        self.assertIsNotNone(res_login)
        assert res_login is not None
        self.assertEqual(res_login.matches, ["[1,JMC]"])

        res_lisp = self.comp("LISP DIF")
        self.assertIsNotNone(res_lisp)
        assert res_lisp is not None
        self.assertEqual(res_lisp.matches, ["DIFF.LSP[1,JMC]"])

        res_sail = self.comp("SAIL LEA")
        self.assertIsNotNone(res_sail)
        assert res_sail is not None
        self.assertEqual(res_sail.matches, ["LEAP.SAI[1,JMC]"])

        res_score = self.comp("SCORE FM")
        self.assertIsNotNone(res_score)
        assert res_score is not None
        self.assertIn("FMBELL", res_score.matches)
        self.assertIn("FMBELL.SCR[MUS,JC]", res_score.matches)

        res_help = self.comp("HELP SAILC")
        self.assertIsNotNone(res_help)
        assert res_help is not None
        self.assertEqual(res_help.matches, ["SAILCHARS"])

        res_read = self.comp("READ STAN-M-5")
        self.assertIsNotNone(res_read)
        assert res_read is not None
        self.assertEqual(res_read.matches, ["STAN-M-5", "STAN-M-51"])

        res_pony = self.comp("PONY BUY YO")
        self.assertIsNotNone(res_pony)
        assert res_pony is not None
        self.assertEqual(res_pony.matches, ["YOGURT"])

        res_set = self.comp("SET BAUD 12")
        self.assertIsNotNone(res_set)
        assert res_set is not None
        self.assertEqual(res_set.matches, ["1200"])

        self.assertIsNone(self.comp("CREATE NOTES.TXT"))

    def test_subshell_completers(self) -> None:
        ed = make_editor_completer()
        self.assertEqual(ed("EX").matches, ["EXIT"])  # type: ignore[union-attr]

        bal = make_ballots_completer()
        self.assertEqual(bal("FIN P").matches, ["PN"])  # type: ignore[union-attr]
        self.assertEqual(bal("DIS FU").matches, ["FULL"])  # type: ignore[union-attr]

        sc = make_score_completer(self.fs, PPN("1", "STU"))
        self.assertIn("TURENA", sc("LOAD TUR").matches)  # type: ignore[union-attr]
        self.assertEqual(sc("SET ATT").matches, ["ATTACK"])  # type: ignore[union-attr]

        sb = make_sambox_completer()
        self.assertEqual(sb("LOAD ST").matches, ["STRIA"])  # type: ignore[union-attr]

        cd = make_conductor_completer()
        self.assertEqual(cd("LOAD CH").matches, ["CHORAL"])  # type: ignore[union-attr]

        adv = make_advent_completer(lambda: ["N", "E"], lambda: ["LAMP", "KEYS"], lambda: ["CAGE"])
        self.assertEqual(adv("GET LA").matches, ["LAMP"])  # type: ignore[union-attr]
        self.assertEqual(adv("DROP CA").matches, ["CAGE"])  # type: ignore[union-attr]

        sw = make_spacewar_completer()
        self.assertEqual(sw("QU").matches, ["QUIT"])  # type: ignore[union-attr]

        lf = make_life_completer(["GLIDER", "ACORN"])
        self.assertEqual(lf("LOAD GL").matches, ["GLIDER"])  # type: ignore[union-attr]

        interp = Lisp16(self.fs, self.term, PPN("1", "STU"))
        lc = make_lisp_completer(interp, self.fs, PPN("1", "STU"))
        self.assertIn("DEFUN", lc("(DEF").matches)  # type: ignore[union-attr]
        self.assertEqual(lc("(DSKIN DIF").matches, ["DIFF.LSP[1,JMC]"])  # type: ignore[union-attr]

        sail_c = make_sail_completer(self.fs, PPN("1", "STU"))
        self.assertEqual(sail_c("LEAP.").matches, ["LEAP.SAI[1,JMC]"])  # type: ignore[union-attr]
        self.assertEqual(sail_c("BEG").matches, ["BEGIN"])  # type: ignore[union-attr]


class TestWAITSPTYAutocomplete(unittest.TestCase):
    def test_waits_pty_tab_utf8_and_live_signals(self) -> None:
        with tempfile.TemporaryDirectory() as data_dir:
            master_fd, slave_fd = pty.openpty()
            env = os.environ.copy()
            env["TERM"] = "dumb"
            env["PYTHONUNBUFFERED"] = "1"
            env["LC_ALL"] = "en_US.UTF-8"
            env["LANG"] = "en_US.UTF-8"
            env["WAITS_NO_HOST_AUDIO"] = "1"
            env["PYTHONPATH"] = str(WAITS_ROOT)

            proc = subprocess.Popen(
                [sys.executable, "-u", str(WAITS_ROOT / "waits.py"), "--data-dir", data_dir, "--demo", "--autocomplete"],
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                cwd=str(WAITS_ROOT),
                env=env,
                start_new_session=True,
                close_fds=True,
            )
            os.close(slave_fd)

            try:
                boot_out = _read_until(master_fd, "JOB 14", timeout=6.0)
                self.assertIn("JOB 14", boot_out)
                _read_until(master_fd, "]", timeout=3.0)
                time.sleep(0.1)

                # Multi-byte UTF-8 SAIL glyph input + backspace, then Ctrl-U
                os.write(master_fd, "λ\x7f".encode("utf-8"))
                time.sleep(0.1)

                # Unique completion: "SYS\t" -> "SYSTAT"
                os.write(master_fd, b"SYS\t")
                sys_out = _read_until(master_fd, "TAT", timeout=3.0)
                self.assertIn("TAT", sys_out)
                os.write(master_fd, b"\r")
                _read_until(master_fd, "KL10", timeout=3.0)

                # 2nd Tab listing: "S\t\t"
                os.write(master_fd, b"S\t\t")
                list_out = _read_until(master_fd, "SYSTAT", timeout=3.0)
                self.assertIn("SCORE", list_out)
                self.assertIn("SAMBOX", list_out)

                # Disable live via SIGUSR2, confirm Tab inserts literal tab, then enable via SIGUSR1
                os.kill(proc.pid, signal.SIGUSR2)
                time.sleep(0.1)
                os.write(master_fd, b"\x15HELP\t\r")
                _read_until(master_fd, "WAITS", timeout=3.0)

                os.kill(proc.pid, signal.SIGUSR1)
                time.sleep(0.1)
                os.write(master_fd, b"KJ\t\r")
                bye_out = _read_until(master_fd, "LOGGED OFF", timeout=4.0)
                self.assertIn("LOGGED OFF", bye_out)
            finally:
                try:
                    os.close(master_fd)
                except OSError:
                    pass
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=3.0)


if __name__ == "__main__":
    unittest.main()

"""Comprehensive unittest suite for the WAITS (SAIL + CCRMA) Emulator."""

from __future__ import annotations

import io
import json
import os
import tempfile
import time
import unittest
import wave
from pathlib import Path

os.environ["WAITS_NO_HOST_AUDIO"] = "1"

from waits.ballots import BallotsSession, parse_searchworks_json
from waits.ccrma import (
    BUILTIN_STUDIES,
    INSTRUMENT_PRESETS,
    bessel_jn,
    format_fm_spectrum,
    parse_pitch_hz,
    parse_score_text,
    render_notes_to_stereo,
)
from waits.fs import PPN, WAITSFileSystem, parse_file_spec
from waits.library import seed_default_library
from waits.lisp16 import Lisp16, format_sexpr, parse_all_sexprs
from waits.monitor import WAITSMonitor
from waits.pub import compile_pub
from waits.sail_chars import format_sail_table, normalize_sail_ascii, render_for_terminal
from waits.sail_lang import execute_sail_source
from waits.tty import Terminal
from waits.webapp import SAFE_WAV_NAME_RE, EmulatorBridge


def _make_term(input_lines: list[str] | None = None, **kwargs: object) -> tuple[Terminal, io.StringIO]:
    in_buf = io.StringIO("\n".join(input_lines or []) + ("\n" if input_lines else ""))
    out_buf = io.StringIO()
    term = Terminal(stdin=in_buf, stdout=out_buf, **kwargs)  # type: ignore[arg-type]
    return term, out_buf


class TestSAILCharsAndFS(unittest.TestCase):
    def test_sail_char_normalization_and_table(self) -> None:
        self.assertIn("LAMBDA", format_sail_table())
        self.assertEqual(normalize_sail_ascii("X ← 5; A ⊗ B ≡ C"), "X := 5; A  ^  B == C")
        self.assertEqual(render_for_terminal("λ α ≤ β", use_unicode=False), "LAMBDA ALPHA <= BETA")

    def test_ppn_and_file_spec_persistence(self) -> None:
        self.assertEqual(str(PPN.parse("mus,jc")), "[MUS,JC]")
        self.assertEqual(str(PPN.parse("[1, jmc]")), "[1,JMC]")
        name, ext, ppn = parse_file_spec("diff.lsp[1,jmc]", PPN("1", "STU"))
        self.assertEqual((name, ext, str(ppn)), ("DIFF", "LSP", "[1,JMC]"))

        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            seed_default_library(fs)
            fs.write_file("TEST", "TXT", PPN("1", "STU"), "hello SAIL")
            fs.set_protection("TEST", "TXT", PPN("1", "STU"), "077")
            tab = fs.charge_pony(PPN("1", "STU"), 0.35)
            self.assertGreaterEqual(tab, 0.85)
            fs.pay_pony(PPN("1", "STU"))
            self.assertEqual(fs.get_pony_tab(PPN("1", "STU")), 0.0)

            fs2 = WAITSFileSystem(tmp)
            loaded = fs2.read_file("TEST", "TXT", PPN("1", "STU"))
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded.content, "hello SAIL")
            self.assertEqual(loaded.protection, "077")


class TestMonitorAndEEditor(unittest.TestCase):
    def test_monitor_commands_and_e_editor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            term, out = _make_term([
                "WHO",
                "FINGER JC",
                "DIR [1,JMC]",
                "MAIL",
                "SEND JC FM question about Chowning bell",
                "PONY BUY YOGURT",
                "PONY PAY",
                "HELP SCORE",
                "READ STAN-M-1",
                "SAILCHARS",
                "E NOTE.TXT",
                "I 1",
                "First page line 1",
                ".",
                "M",
                "I 1",
                "Second page line 1",
                ".",
                "Q",
                "TYPE NOTE.TXT",
                "COPY NOTE2.TXT=NOTE.TXT",
                "RENAME NOTE3.TXT=NOTE2.TXT",
                "DELETE NOTE3.TXT",
                "KJOB",
            ])
            mon = WAITSMonitor(fs=fs, term=term)
            mon.run_session(auto_ppn="[1,STU]")
            txt = out.getvalue()
            self.assertIn("John McCarthy", txt)
            self.assertIn("Knoll / CCRMA", txt)
            self.assertIn("DIFF   LSP", txt)
            self.assertIn("Welcome to CCRMA & SAIL!", txt)
            self.assertIn("Peach Yogurt", txt)
            self.assertIn("PONY tab settled", txt)
            self.assertIn("BESSEL", txt.upper())
            self.assertIn("STAN-M-1", txt)
            self.assertIn("[PAGE BREAK]", txt)
            self.assertIn("LOGGED OFF SU-AI", txt)
            wf = fs.read_file("NOTE", "TXT", PPN("1", "STU"))
            self.assertIsNotNone(wf)
            assert wf is not None
            self.assertIn("\f", wf.content)
            # Auto-reply from JC should have landed in STU mail
            self.assertTrue(any("Chowning" in m.body or "1:1.414" in m.body for m in fs.get_mail("STU")))


class TestLispSailPub(unittest.TestCase):
    def test_lisp16_primitives_and_dskin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            seed_default_library(fs)
            term, out = _make_term()
            lisp = Lisp16(fs, term, PPN("1", "STU"))
            val = lisp.eval(parse_all_sexprs("(MAPCAR (LAMBDA (X) (TIMES X X)) '(1 2 3 4))")[0])
            self.assertEqual(format_sexpr(val), "(1 4 9 16)")
            prog_val = lisp.eval(
                parse_all_sexprs("(PROG (N S) (SETQ N 4 S 0) LOOP (COND ((ZEROP N) (RETURN S))) (SETQ S (PLUS S N) N (SUB1 N)) (GO LOOP))")[0]
            )
            self.assertEqual(prog_val, 10)
            lisp.eval(parse_all_sexprs("(DSKIN DIFF.LSP[1,JMC])")[0])
            lisp.eval(parse_all_sexprs("(DSKIN MC91.LSP[1,JMC])")[0])
            txt = out.getvalue()
            self.assertIn("DERIV-OF-X^4 = (TIMES 4 (EXPT X 3))", txt)
            self.assertIn("MC91-87 = 91", txt)

    def test_sail_language_and_leap_triples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            seed_default_library(fs)
            term, out = _make_term()
            wf = fs.read_file("LEAP", "SAI", PPN("1", "JMC"))
            assert wf is not None
            execute_sail_source(wf.content, term)
            sieve = fs.read_file("SIEVE", "SAI", PPN("1", "3"))
            assert sieve is not None
            execute_sail_source(sieve.content, term)
            txt = out.getvalue()
            self.assertIn("CHOWNING INVENTED: FM_SYNTH", txt)
            self.assertIn("TOTAL PRIMES: 17", txt)

    def test_pub_document_compiler(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            seed_default_library(fs)
            wf = fs.read_file("STANM1", "PUB", PPN("DOC", "MUS"))
            assert wf is not None
            doc = compile_pub(wf.content)
            self.assertIn("TABLE OF CONTENTS", doc)
            self.assertIn("1. INTRODUCTION TO FREQUENCY MODULATION", doc)
            self.assertIn("PAGE 1", doc)


class TestCCRMAMusicStack(unittest.TestCase):
    def test_bessel_and_pitch_parsing(self) -> None:
        self.assertAlmostEqual(bessel_jn(0, 0.0), 1.0, places=6)
        self.assertAlmostEqual(bessel_jn(1, 0.0), 0.0, places=6)
        self.assertAlmostEqual(parse_pitch_hz("A4"), 440.0, places=3)
        self.assertGreater(parse_pitch_hz("A4+50C"), 440.0)
        spec = format_fm_spectrum(INSTRUMENT_PRESETS["FMBELL"], 261.63)
        self.assertIn("J+0(I)", spec)

    def test_score_sambox_and_conductor_wav_generation(self) -> None:
        for study in ("FMBELL", "BRASS", "TURENA", "MUSV"):
            tempo, notes = parse_score_text(BUILTIN_STUDIES[study])
            self.assertGreater(len(notes), 0)
            l_buf, r_buf = render_notes_to_stereo(notes, tempo, INSTRUMENT_PRESETS)
            self.assertGreater(max(abs(x) for x in l_buf), 0.01)
            self.assertEqual(len(l_buf), len(r_buf))

        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            term, out = _make_term([
                "SCORE FMBELL",
                "WAVE",
                "SPECTRUM",
                "RENDER testbell",
                "PLAY",
                "BYE",
                "SAMBOX",
                "ALLOC 64 32",
                "STATUS",
                "DAC",
                "BYE",
                "CONDUCTOR CHORAL",
                "BATON 0.5 -0.2",
                "PERFORM",
                "BYE",
                "KJOB",
            ])
            mon = WAITSMonitor(fs=fs, term=term)
            mon.run_session(auto_ppn="[1,STU]")
            txt = out.getvalue()
            self.assertIn("CCRMA OSCILLOSCOPE", txt)
            self.assertIn("64/256 IN USE", txt)
            self.assertIn("RADIO BATON ANTENNA PLATE", txt)
            wavs = list(fs.audio_dir.glob("*.wav"))
            self.assertGreaterEqual(len(wavs), 3)
            with wave.open(str(wavs[0]), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 2)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertGreater(wf.getnframes(), 1000)


class TestBallotsAndDemos(unittest.TestCase):
    def test_ballots_offline_and_searchworks_json(self) -> None:
        term, out = _make_term([
            "FIN PN CHOWNING",
            "FIN SU COMPUTER MUSIC",
            "FIN S1 OR S2",
            "DIS FULL 1",
            "DIS MARC 1",
            "BYE",
        ])
        sess = BallotsSession(term)
        sess.run()
        txt = out.getvalue()
        self.assertIn("STAN-M-1", txt)
        self.assertIn("852", txt)

        # Blacklight JSON:API mock
        jsonapi_payload = json.dumps({
            "data": [{
                "id": "12345",
                "attributes": {
                    "title_display": "Digital Sound Synthesis at CCRMA",
                    "author_person_display": "Chowning, John M.",
                    "imprint_display": "Stanford, Calif., 1978",
                    "pub_year": "1978",
                    "callnum_search": "ML1092 .C5",
                    "building_facet": "Braun Music",
                },
            }]
        }).encode("utf-8")
        recs = parse_searchworks_json(jsonapi_payload, max_year=1982)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].year, 1978)

        # Solr docs mock + year filtering
        solr_payload = json.dumps({
            "response": {
                "docs": [
                    {"id": "1", "title_display": "Old Book", "pub_year_isi": 1975},
                    {"id": "2", "title_display": "Future Book", "pub_year_isi": 2010},
                ]
            }
        }).encode("utf-8")
        recs2 = parse_searchworks_json(solr_payload, max_year=1982)
        self.assertEqual([r.title for r in recs2], ["Old Book"])

    def test_classic_demos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fs = WAITSFileSystem(tmp)
            term, out = _make_term([
                "PARRY",
                "Tell me about the Mafia",
                "STATUS",
                "BYE",
                "ADVENT",
                "E",
                "GET LAMP",
                "GET KEYS",
                "W",
                "S",
                "S",
                "S",
                "D",
                "LIGHT LAMP",
                "W",
                "XYZZY",
                "SCORE",
                "QUIT",
                "LIFE",
                "STEP 2",
                "QUIT",
                "SPACEW",
                "TF",
                "Q",
                "KJOB",
            ])
            mon = WAITSMonitor(fs=fs, term=term)
            mon.run_session(auto_ppn="[1,STU]")
            txt = out.getvalue()
            self.assertIn("Bay Meadows", txt)
            self.assertIn("PARRY AFFECT STATE", txt)
            self.assertIn("Debris Room", txt)
            self.assertIn("LIFE GEN 2", txt)
            self.assertIn("SPACEWAR!", txt)

    def test_webapp_bridge_smoke(self) -> None:
        self.assertTrue(SAFE_WAV_NAME_RE.match("ccrma_fmbell_123.wav"))
        self.assertFalse(SAFE_WAV_NAME_RE.match("../secret.wav"))
        with tempfile.TemporaryDirectory() as tmp:
            bridge = EmulatorBridge(data_dir=tmp, force_pipe=True)
            status = bridge.start("waits", auto_demo=True)
            self.assertTrue(status["running"])
            q, _ = bridge.subscribe_with_replay()
            bridge.send_input("WHO\nKJOB\n")
            collected = []
            deadline = time.time() + 4.0
            while time.time() < deadline:
                try:
                    ev = q.get(timeout=0.3)
                    if ev and ev.get("type") == "output":
                        collected.append(ev["text"])
                        if "LOGGED OFF" in "".join(collected):
                            break
                except Exception:
                    break
            bridge.stop()
            joined = "".join(collected)
            self.assertIn("WAITS 9.18", joined)


if __name__ == "__main__":
    unittest.main()

"""CCRMA Computer Music Stack: MUS10, MUSIC V, SCORE, Samson Box, and Conductor.

NOTE: This module is a clean-room Python 3 reconstruction based on published
CCRMA technical reports (STAN-M-1, STAN-M-3, STAN-M-5, STAN-M-51) and papers
by John Chowning, Leland Smith, Peter Samson, and Max Mathews. It is NOT
original PDP-10 binary/FAIL code.

Zero-dependency pure-Python DSP features:
- Chowning 1973 dynamic FM synthesis (time-varying index, harmonic/inharmonic
  c:m ratios, vibrato, stereo spatial trajectory, Schroeder reverb)
- Max Mathews MUSIC V wavetable additive synthesis (harmonic partial weights)
- Leland Smith SCORE note-list parser (C4, FS4, BF3, cents C4+14C, W/H/Q/E/S)
- Bessel function J_n(I) FM sideband analyzer & ASCII waveform/spatial plots
- Pure-Python 16-bit PCM stereo WAV rendering & host playback
- Samson Box (256 generators / 128 modifiers) allocation & patch monitor
- Max Mathews Radio Baton & Conductor expressive performance mode
"""

from __future__ import annotations

import array
import copy
import math
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from waits.fs import PPN, WAITSFileSystem
from waits.tty import Terminal, WAITSInterrupt

SAMPLE_RATE = 22050

NOTE_SEMITONES: Dict[str, int] = {
    "C": 0, "CS": 1, "C#": 1, "DF": 1, "DB": 1,
    "D": 2, "DS": 3, "D#": 3, "EF": 3, "EB": 3,
    "E": 4, "FF": 4, "FB": 4, "ES": 5, "E#": 5,
    "F": 5, "FS": 6, "F#": 6, "GF": 6, "GB": 6,
    "G": 7, "GS": 8, "G#": 8, "AF": 8, "AB": 8,
    "A": 9, "AS": 10, "A#": 10, "BF": 10, "BB": 10,
    "B": 11, "CF": 11, "CB": 11, "BS": 0, "B#": 0,
}

NOTE_RE = re.compile(
    r"^([A-G](?:S|F|#|B)?)(-?\d)(?:([+-]\d+(?:\.\d+)?)C)?$",
    re.IGNORECASE,
)
RHYTHM_BEATS: Dict[str, float] = {
    "W": 4.0,
    "H": 2.0,
    "Q": 1.0,
    "E": 0.5,
    "S": 0.25,
}


def bessel_jn(n: int, x: float) -> float:
    """Pure-Python Bessel function of the first kind J_n(x) via power series."""
    order = abs(n)
    half_x = x * 0.5
    total = 0.0
    for k in range(32):
        # term = (-1)^k * (x/2)^(2k + order) / (k! * (k + order)!)
        num = math.pow(half_x, 2 * k + order)
        den = math.factorial(k) * math.factorial(k + order)
        term = num / den
        if k % 2 == 1:
            term = -term
        total += term
        if abs(term) < 1e-12 and k > 2:
            break
    if n < 0 and (abs(n) % 2 == 1):
        return -total
    return total


def parse_pitch_hz(token: str) -> float:
    """Parse a SCORE pitch (C4, FS4, BF3, C4+14C) or frequency (440, 440HZ) into Hz."""
    raw = token.strip().upper()
    if raw.endswith("HZ"):
        return max(20.0, float(raw[:-2]))
    try:
        return max(20.0, float(raw))
    except ValueError:
        pass
    m = NOTE_RE.match(raw)
    if not m:
        raise ValueError(f"Invalid SCORE pitch: {token!r}")
    note_name = m.group(1).upper()
    octave = int(m.group(2))
    cents = float(m.group(3) or 0.0)
    semitone = NOTE_SEMITONES[note_name]
    midi = (octave + 1) * 12 + semitone + (cents / 100.0)
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def parse_dur_beats(token: str) -> float:
    raw = token.strip().upper()
    if raw in RHYTHM_BEATS:
        return RHYTHM_BEATS[raw]
    if raw.endswith(".") and raw[:-1] in RHYTHM_BEATS:
        return RHYTHM_BEATS[raw[:-1]] * 1.5
    return max(0.02, float(raw))


@dataclass
class CCRMAInstrument:
    """MUS10 / MUSIC V instrument definition."""

    name: str
    engine: str = "FM"  # "FM" (Chowning) or "ADDITIVE" (Mathews MUSIC V)
    carrier_ratio: float = 1.0
    mod_ratio: float = 1.0
    index_start: float = 0.2
    index_peak: float = 4.0
    index_end: float = 0.5
    attack: float = 0.03
    decay: float = 0.15
    sustain: float = 0.72
    release: float = 0.12
    vib_rate: float = 4.8
    vib_depth: float = 0.003
    partials: List[float] = field(
        default_factory=lambda: [1.0, 0.5, 0.25, 0.12, 0.06, 0.03]
    )
    reverb_mix: float = 0.18


INSTRUMENT_PRESETS: Dict[str, CCRMAInstrument] = {
    "FMBELL": CCRMAInstrument(
        name="FMBELL",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=1.4142,
        index_start=7.5,
        index_peak=8.0,
        index_end=0.4,
        attack=0.005,
        decay=0.55,
        sustain=0.25,
        release=0.45,
        vib_rate=0.0,
        vib_depth=0.0,
        reverb_mix=0.24,
    ),
    "BRASS": CCRMAInstrument(
        name="BRASS",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=1.0,
        index_start=0.4,
        index_peak=5.2,
        index_end=2.2,
        attack=0.08,
        decay=0.14,
        sustain=0.78,
        release=0.10,
        vib_rate=5.0,
        vib_depth=0.003,
        reverb_mix=0.16,
    ),
    "CLARIN": CCRMAInstrument(
        name="CLARIN",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=2.0,
        index_start=0.5,
        index_peak=2.8,
        index_end=1.4,
        attack=0.04,
        decay=0.10,
        sustain=0.82,
        release=0.09,
        vib_rate=4.6,
        vib_depth=0.004,
        reverb_mix=0.18,
    ),
    "WOODWN": CCRMAInstrument(
        name="WOODWN",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=3.0,
        index_start=0.3,
        index_peak=2.4,
        index_end=1.0,
        attack=0.05,
        decay=0.12,
        sustain=0.75,
        release=0.10,
        vib_rate=4.4,
        vib_depth=0.003,
        reverb_mix=0.15,
    ),
    "DRUM": CCRMAInstrument(
        name="DRUM",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=1.732,
        index_start=9.0,
        index_peak=9.5,
        index_end=0.2,
        attack=0.003,
        decay=0.18,
        sustain=0.12,
        release=0.12,
        vib_rate=0.0,
        vib_depth=0.0,
        reverb_mix=0.14,
    ),
    "SOPRAN": CCRMAInstrument(
        name="SOPRAN",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=1.0,
        index_start=0.8,
        index_peak=3.2,
        index_end=1.6,
        attack=0.10,
        decay=0.15,
        sustain=0.84,
        release=0.16,
        vib_rate=5.8,
        vib_depth=0.007,
        reverb_mix=0.22,
    ),
    "TURENA": CCRMAInstrument(
        name="TURENA",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=1.414,
        index_start=1.2,
        index_peak=5.6,
        index_end=0.8,
        attack=0.04,
        decay=0.28,
        sustain=0.60,
        release=0.25,
        vib_rate=3.8,
        vib_depth=0.004,
        reverb_mix=0.30,
    ),
    "STRIA": CCRMAInstrument(
        name="STRIA",
        engine="FM",
        carrier_ratio=1.0,
        mod_ratio=1.6180339,
        index_start=0.6,
        index_peak=4.8,
        index_end=1.1,
        attack=0.22,
        decay=0.40,
        sustain=0.68,
        release=0.40,
        vib_rate=2.2,
        vib_depth=0.002,
        reverb_mix=0.32,
    ),
    "MUSV": CCRMAInstrument(
        name="MUSV",
        engine="ADDITIVE",
        partials=[1.0, 0.62, 0.44, 0.30, 0.20, 0.14, 0.08, 0.04],
        attack=0.04,
        decay=0.14,
        sustain=0.78,
        release=0.14,
        vib_rate=4.5,
        vib_depth=0.003,
        reverb_mix=0.16,
    ),
}


@dataclass
class ScoreNote:
    instrument: str
    start_beat: float
    dur_beats: float
    freq_hz: float
    amp: float
    carrier_ratio: Optional[float] = None
    mod_ratio: Optional[float] = None
    peak_index: Optional[float] = None
    pan_start: float = 0.0
    pan_end: float = 0.0


BUILTIN_STUDIES: Dict[str, str] = {
    "FMBELL": """PRECEDE;
COMMENT Chowning 1973 FM Bell Study;
TEMPO 72;
PLAY;
FMBELL 0.00 2.40 C4 0.85 1.0 1.414 7.5;
FMBELL 0.80 2.40 G4 0.78 1.0 1.414 7.5;
FMBELL 1.60 2.80 E5 0.82 1.0 1.414 8.0;
FMBELL 2.50 3.20 C5 0.90 1.0 1.414 8.5;
FINISH;""",
    "BRASS": """PRECEDE;
COMMENT Chowning 1973 Dynamic FM Brass Fanfare;
TEMPO 108;
PLAY;
BRASS 0.00 0.50 C4 0.80;
BRASS 0.50 0.50 G4 0.82;
BRASS 1.00 0.50 C5 0.88;
BRASS 1.50 1.50 E5 0.92;
FINISH;""",
    "TURENA": """PRECEDE;
COMMENT Homage to John Chowning's Turenas (Spatial FM);
TEMPO 80;
PLAY;
TURENA 0.00 1.80 D4 0.82 -0.80 0.80;
TURENA 0.90 1.80 A4 0.78 0.80 -0.80;
TURENA 1.80 2.20 F4+14C 0.85 -0.60 0.90;
TURENA 2.60 2.60 C5 0.88 0.90 0.00;
FINISH;""",
    "STRIA": """PRECEDE;
COMMENT Homage to John Chowning's Stria (Golden Ratio Phi FM);
TEMPO 60;
PLAY;
STRIA 0.00 3.00 A3 0.75 1.0 1.618 4.2;
STRIA 1.20 3.00 E4 0.72 1.0 1.618 4.8;
STRIA 2.40 3.50 CS5 0.70 1.618 2.618 5.4;
FINISH;""",
    "CHORAL": """PRECEDE;
COMMENT Max Mathews Conductor Study Chorale;
TEMPO 84;
PLAY;
CLARIN 0.00 0.80 C4 0.72;
CLARIN 0.80 0.80 E4 0.76;
CLARIN 1.60 0.80 G4 0.82;
CLARIN 2.40 1.00 A4 0.86;
CLARIN 3.40 0.80 G4 0.80;
CLARIN 4.20 1.40 C5 0.90;
FINISH;""",
    "MUSV": """PRECEDE;
COMMENT Max Mathews MUSIC V Additive Synthesis Study;
TEMPO 96;
PLAY;
MUSV 0.00 0.75 A4 0.80;
MUSV 0.75 0.75 B4 0.82;
MUSV 1.50 0.75 CS5 0.85;
MUSV 2.25 1.25 E5 0.90;
FINISH;""",
}


def parse_score_text(text: str) -> Tuple[float, List[ScoreNote]]:
    """Parse a SCORE note-list script into (tempo_bpm, notes)."""
    tempo = 90.0
    notes: List[ScoreNote] = []
    # Split on semicolons or newlines
    statements = re.split(r"[;\n]+", text)
    for raw in statements:
        stmt = raw.strip()
        if not stmt:
            continue
        upper = stmt.upper()
        if upper.startswith(("COMMENT", "REM", "!", "PRECEDE", "PLAY", "FINISH", "END")):
            continue
        if upper.startswith("TEMPO "):
            parts = stmt.split()
            if len(parts) >= 2:
                tempo = max(20.0, min(300.0, float(parts[1])))
            continue

        tokens = stmt.split()
        if len(tokens) < 5:
            continue
        instr = tokens[0].upper()
        if instr not in INSTRUMENT_PRESETS:
            # Allow generic note lines defaulting to FMBELL/BRASS
            instr = "CLARIN"
        start_b = max(0.0, float(tokens[1]))
        dur_b = parse_dur_beats(tokens[2])
        freq_hz = parse_pitch_hz(tokens[3])
        amp = max(0.02, min(1.0, float(tokens[4])))

        c_ratio = None
        m_ratio = None
        pk_idx = None
        pan_s = 0.0
        pan_e = 0.0

        extras = [float(x) for x in tokens[5:]]
        if instr in ("TURENA",):
            if len(extras) >= 2:
                pan_s = max(-1.0, min(1.0, extras[0]))
                pan_e = max(-1.0, min(1.0, extras[1]))
        else:
            if len(extras) >= 1:
                c_ratio = extras[0]
            if len(extras) >= 2:
                m_ratio = extras[1]
            if len(extras) >= 3:
                pk_idx = extras[2]
            if len(extras) >= 4:
                pan_s = pan_e = max(-1.0, min(1.0, extras[3]))

        notes.append(
            ScoreNote(
                instrument=instr,
                start_beat=start_b,
                dur_beats=dur_b,
                freq_hz=freq_hz,
                amp=amp,
                carrier_ratio=c_ratio,
                mod_ratio=m_ratio,
                peak_index=pk_idx,
                pan_start=pan_s,
                pan_end=pan_e,
            )
        )
    return tempo, notes


def _adsr_envelope(
    t: float,
    dur: float,
    attack: float,
    decay: float,
    sustain: float,
    release: float,
) -> float:
    a = min(attack, dur * 0.4)
    r = min(release, dur * 0.45)
    d = min(decay, max(0.0, dur - a - r))
    if t < 0.0 or t > dur:
        return 0.0
    if t < a and a > 0:
        return t / a
    if t < a + d and d > 0:
        return 1.0 - (1.0 - sustain) * ((t - a) / d)
    if t >= dur - r and r > 0:
        return sustain * max(0.0, (dur - t) / r)
    return sustain


def _apply_schroeder_reverb(
    left: List[float],
    right: List[float],
    mix: float,
    sample_rate: int = SAMPLE_RATE,
) -> Tuple[List[float], List[float]]:
    if mix <= 0.01:
        return left, right
    delays = [int(0.0297 * sample_rate), int(0.0371 * sample_rate), int(0.0437 * sample_rate)]
    gains = [0.68, 0.63, 0.58]
    n = len(left)
    wet_l = [0.0] * n
    wet_r = [0.0] * n
    for idx, (d, g) in enumerate(zip(delays, gains)):
        buf_l = [0.0] * n
        buf_r = [0.0] * n
        d_r = d + (idx * 37 + 19)
        for i in range(n):
            in_l = left[i] + (buf_l[i - d] * g if i >= d else 0.0)
            in_r = right[i] + (buf_r[i - d_r] * g if i >= d_r else 0.0)
            buf_l[i] = in_l
            buf_r[i] = in_r
            wet_l[i] += in_l * 0.33
            wet_r[i] += in_r * 0.33
    dry = 1.0 - mix
    out_l = [left[i] * dry + wet_l[i] * mix for i in range(n)]
    out_r = [right[i] * dry + wet_r[i] * mix for i in range(n)]
    return out_l, out_r


def render_notes_to_stereo(
    notes: List[ScoreNote],
    tempo_bpm: float,
    instruments: Dict[str, CCRMAInstrument],
    *,
    rubato: float = 0.0,
    dyn_scale: float = 1.0,
    bright_scale: float = 1.0,
    sample_rate: int = SAMPLE_RATE,
) -> Tuple[List[float], List[float]]:
    """Synthesize a list of ScoreNotes into stereo float buffers (-1..1)."""
    if not notes:
        return [0.0] * int(0.2 * sample_rate), [0.0] * int(0.2 * sample_rate)

    sec_per_beat = 60.0 / max(20.0, tempo_bpm)
    max_end_sec = 0.0
    computed_events: List[Tuple[float, float, ScoreNote, CCRMAInstrument]] = []

    for i, note in enumerate(notes):
        # Expressive rubato subtly stretches phrase centers (Mathews Conductor feel)
        phase = (i / max(1, len(notes) - 1)) * math.pi
        rubato_shift = rubato * 0.14 * math.sin(phase)
        start_s = max(0.0, (note.start_beat + rubato_shift) * sec_per_beat)
        dur_s = max(0.04, note.dur_beats * sec_per_beat * (1.0 + rubato * 0.08 * math.sin(phase)))
        instr = instruments.get(note.instrument, INSTRUMENT_PRESETS["FMBELL"])
        max_end_sec = max(max_end_sec, start_s + dur_s)
        computed_events.append((start_s, dur_s, note, instr))

    tail_sec = 0.35
    total_samples = int((max_end_sec + tail_sec) * sample_rate) + 1
    buf_l = [0.0] * total_samples
    buf_r = [0.0] * total_samples
    reverb_acc = 0.0

    two_pi = 2.0 * math.pi
    for start_s, dur_s, note, instr in computed_events:
        reverb_acc = max(reverb_acc, instr.reverb_mix)
        start_idx = int(start_s * sample_rate)
        n_samp = int(dur_s * sample_rate)
        c_ratio = note.carrier_ratio if note.carrier_ratio is not None else instr.carrier_ratio
        m_ratio = note.mod_ratio if note.mod_ratio is not None else instr.mod_ratio
        idx_peak = (note.peak_index if note.peak_index is not None else instr.index_peak) * bright_scale
        idx_start = instr.index_start * bright_scale
        idx_end = instr.index_end * bright_scale
        amp_scale = note.amp * dyn_scale * 0.48

        c_phase = 0.0
        m_phase = 0.0
        for k in range(n_samp):
            pos = start_idx + k
            if pos >= total_samples:
                break
            t = k / sample_rate
            u = t / dur_s
            env = _adsr_envelope(
                t, dur_s, instr.attack, instr.decay, instr.sustain, instr.release
            )
            vib = 1.0 + instr.vib_depth * math.sin(two_pi * instr.vib_rate * t) if instr.vib_rate > 0 else 1.0
            f0 = note.freq_hz * vib

            if instr.engine == "ADDITIVE":
                sig = 0.0
                for h_idx, weight in enumerate(instr.partials, start=1):
                    if weight <= 0.0:
                        continue
                    sig += weight * math.sin(c_phase * h_idx)
                c_phase += two_pi * f0 / sample_rate
                norm_sum = sum(instr.partials) or 1.0
                sample = (sig / norm_sum) * env * amp_scale
            else:
                # Dynamic Chowning FM envelope for modulation index
                if u < 0.25:
                    idx_t = idx_start + (idx_peak - idx_start) * (u / 0.25)
                else:
                    idx_t = idx_peak + (idx_end - idx_peak) * ((u - 0.25) / 0.75)

                fc = f0 * c_ratio
                fm = f0 * m_ratio
                m_phase += two_pi * fm / sample_rate
                c_phase += two_pi * fc / sample_rate
                mod_sig = idx_t * math.sin(m_phase)
                sample = math.sin(c_phase + mod_sig) * env * amp_scale

            pan = note.pan_start + (note.pan_end - note.pan_start) * u
            angle = (pan + 1.0) * (math.pi * 0.25)
            buf_l[pos] += sample * math.cos(angle)
            buf_r[pos] += sample * math.sin(angle)

    buf_l, buf_r = _apply_schroeder_reverb(buf_l, buf_r, reverb_acc, sample_rate)

    peak = max(
        1e-6,
        max((abs(x) for x in buf_l), default=0.0),
        max((abs(x) for x in buf_r), default=0.0),
    )
    if peak > 0.92:
        scale = 0.92 / peak
        buf_l = [x * scale for x in buf_l]
        buf_r = [x * scale for x in buf_r]
    return buf_l, buf_r


def write_stereo_wav(
    path: Path,
    left: List[float],
    right: List[float],
    sample_rate: int = SAMPLE_RATE,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array("h")
    for l_val, r_val in zip(left, right):
        il = max(-32767, min(32767, int(l_val * 32767.0)))
        ir = max(-32767, min(32767, int(r_val * 32767.0)))
        pcm.append(il)
        pcm.append(ir)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    return path


def play_wav_file(path: Path, term: Terminal) -> None:
    """Announce WAV path and play via host player when interactive and permitted."""
    term.writeline(f"SYNTHESIZED CCRMA AUDIO -> {path}")
    if os.environ.get("WAITS_NO_HOST_AUDIO") == "1" or not term.is_interactive:
        return
    if sys.platform == "darwin" and shutil.which("afplay"):
        subprocess.Popen(["afplay", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shutil.which("aplay"):
        subprocess.Popen(["aplay", "-q", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shutil.which("paplay"):
        subprocess.Popen(["paplay", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def format_ascii_waveform(samples: List[float], width: int = 60, height: int = 11) -> str:
    """Render a compact ASCII oscilloscope plot of the first ~12ms of audio."""
    window = samples[: max(width, min(len(samples), 320))]
    if not window:
        return "(no audio samples)"
    peak = max((abs(x) for x in window), default=1.0) or 1.0
    cols = []
    step = max(1, len(window) // width)
    for c in range(width):
        idx = min(len(window) - 1, c * step)
        cols.append(window[idx] / peak)

    mid = height // 2
    grid = [[" " for _ in range(width)] for _ in range(height)]
    for x in range(width):
        grid[mid][x] = "-"
        row = mid - int(round(cols[x] * mid))
        row = max(0, min(height - 1, row))
        grid[row][x] = "*"
    lines = ["CCRMA OSCILLOSCOPE (TIME DOMAIN):"]
    for r, row_chars in enumerate(grid):
        prefix = "+1 |" if r == 0 else (" 0 |" if r == mid else ("-1 |" if r == height - 1 else "   |"))
        lines.append(prefix + "".join(row_chars))
    return "\n".join(lines)


def format_fm_spectrum(instr: CCRMAInstrument, base_hz: float = 440.0) -> str:
    """Render Chowning FM Bessel sideband spectrum J_n(I) as an ASCII bar chart."""
    idx = instr.index_peak
    fc = base_hz * instr.carrier_ratio
    fm = base_hz * instr.mod_ratio
    lines = [
        f"CHOWNING FM BESSEL SPECTRUM  ({instr.name}: fc={fc:.1f} Hz, fm={fm:.1f} Hz, I={idx:.2f})"
    ]
    if instr.engine == "ADDITIVE":
        lines = [f"MATHEWS MUSIC V HARMONIC SPECTRUM ({instr.name}, f0={base_hz:.1f} Hz)"]
        for k, amp in enumerate(instr.partials, start=1):
            bar = "#" * int(round(amp * 30))
            lines.append(f"  H{k:02d} ({base_hz * k:7.1f} Hz): {amp:5.3f} |{bar}")
        return "\n".join(lines)

    for n in range(-4, 5):
        side_freq = abs(fc + n * fm)
        amp = abs(bessel_jn(n, idx))
        bar = "#" * int(round(amp * 32))
        sign = "-" if (fc + n * fm) < 0 else " "
        lines.append(
            f"  J{n:+d}(I) -> {side_freq:7.1f} Hz{sign}: {amp:5.3f} |{bar}"
        )
    return "\n".join(lines)


def format_spatial_plot(notes: List[ScoreNote]) -> str:
    """Render a 2D quadraphonic listener room diagram showing note azimuths."""
    w, h = 41, 11
    grid = [[" " for _ in range(w)] for _ in range(h)]
    for x in range(w):
        grid[0][x] = "-"
        grid[h - 1][x] = "-"
    for y in range(h):
        grid[y][0] = "|"
        grid[y][w - 1] = "|"
    grid[0][0] = grid[0][w - 1] = grid[h - 1][0] = grid[h - 1][w - 1] = "+"
    # Speakers at corners, listener in center
    grid[1][2] = "1"
    grid[1][w - 3] = "2"
    grid[h - 2][2] = "3"
    grid[h - 2][w - 3] = "4"
    grid[h // 2][w // 2] = "L"

    for i, n in enumerate(notes[:9]):
        for frac, ch in ((0.0, str(i + 1)), (0.5, "*"), (1.0, ">")):
            pan = n.pan_start + (n.pan_end - n.pan_start) * frac
            px = int(round(((pan + 1.0) * 0.5) * (w - 5))) + 2
            py = 2 + int(round((1.0 - abs(pan) * 0.5) * 2))
            py = max(1, min(h - 2, py))
            if grid[py][px] == " ":
                grid[py][px] = ch

    lines = ["CHOWNING QUADRAPHONIC SOUND ROOM (L = LISTENER, 1..4 = SPEAKERS):"]
    lines.extend("".join(row) for row in grid)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Interactive SCORE / MUS10 Workstation
# ---------------------------------------------------------------------------

def run_score_session(
    fs: WAITSFileSystem,
    term: Terminal,
    ppn: PPN,
    initial_target: Optional[str] = None,
) -> None:
    """Interactive Leland Smith SCORE & Chowning MUS10 synthesis workstation."""
    instruments = copy.deepcopy(INSTRUMENT_PRESETS)
    current_name = "FMBELL"
    current_text = BUILTIN_STUDIES["FMBELL"]
    tempo_bpm, notes = parse_score_text(current_text)

    def load_target(target: str) -> None:
        nonlocal current_name, current_text, tempo_bpm, notes
        key = target.strip().upper()
        if key in BUILTIN_STUDIES:
            current_name = key
            current_text = BUILTIN_STUDIES[key]
            tempo_bpm, notes = parse_score_text(current_text)
            term.writeline(f"LOADED STUDY {current_name} ({len(notes)} notes, TEMPO {tempo_bpm:g})")
            return
        wf = fs.resolve_file(
            target,
            ppn,
            search_exts=("SCR", "MUS", ""),
            fallback_ppns=(PPN("MUS", "JC"), PPN("MUS", "MVM"), PPN("MUS", "LCS")),
        )
        if wf is not None:
            current_name = wf.name
            current_text = wf.content
            tempo_bpm, notes = parse_score_text(current_text)
            term.writeline(f"LOADED {wf.full_name}{wf.ppn} ({len(notes)} notes, TEMPO {tempo_bpm:g})")
            return
        term.writeline(f"Study or SCORE file {target!r} not found. Available studies: {', '.join(BUILTIN_STUDIES)}")

    term.writeline("CCRMA MUS10 / SCORE COMPILER (STAN-M-1 / STAN-M-3)")
    if initial_target:
        load_target(initial_target)
    else:
        term.writeline(f"Study: {current_name} ({len(notes)} notes, TEMPO {tempo_bpm:g}). Type HELP or PLAY.")

    from waits.complete import make_score_completer

    score_completer = make_score_completer(fs, ppn)
    while True:
        try:
            raw = term.readline("SCORE> ", completer=score_completer).strip()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not raw:
            continue

        parts = raw.split()
        cmd = parts[0].upper()

        if cmd in ("BYE", "EXIT", "QUIT", "Q"):
            break
        if cmd in ("HELP", "?"):
            term.writeline(
                "SCORE COMMANDS:\n"
                "  LOAD <study|file>   - Load FMBELL, BRASS, TURENA, STRIA, CHORAL, MUSV or .SCR\n"
                "  LIST                - Display SCORE source lines\n"
                "  INS [name]          - Show instrument FM / MUSIC V parameters\n"
                "  SET <param> <val>   - Tune CARRIER, MOD, INDEX, PEAK, ATTACK, DECAY, REVERB, TEMPO\n"
                "  NOTE <ins> <s> <d> <pitch> <amp> - Append a note statement\n"
                "  CLEAR               - Clear current note list\n"
                "  COMPILE             - Parse & verify SCORE event list\n"
                "  WAVE                - Plot ASCII time-domain waveform\n"
                "  SPECTRUM [hz]       - Plot Chowning FM Bessel J_n(I) sideband spectrum\n"
                "  SPATIAL             - Plot Chowning quadraphonic spatial trajectory\n"
                "  RENDER [name]       - Render stereo 16-bit WAV into ~/.waits/audio/\n"
                "  PLAY [note|study]   - Render WAV and play audio\n"
                "  SAVE <file.scr>     - Save SCORE source to your [PRJ,PRG] directory\n"
                "  BYE                 - Return to WAITS monitor"
            )
            continue
        if cmd == "LOAD" and len(parts) >= 2:
            load_target(parts[1])
        elif cmd == "LIST":
            term.writeline(current_text)
        elif cmd in ("INS", "PATCH"):
            iname = parts[1].upper() if len(parts) >= 2 else (notes[0].instrument if notes else "FMBELL")
            ins = instruments.get(iname, instruments["FMBELL"])
            term.writeline(
                f"INSTRUMENT {ins.name} ({ins.engine}): "
                f"c:m={ins.carrier_ratio:g}:{ins.mod_ratio:g}  "
                f"I={ins.index_start:g}->{ins.index_peak:g}->{ins.index_end:g}  "
                f"ADSR=({ins.attack:.3f},{ins.decay:.2f},{ins.sustain:.2f},{ins.release:.2f})  "
                f"REV={ins.reverb_mix:.2f}"
            )
        elif cmd == "SET" and len(parts) >= 3:
            param = parts[1].upper()
            try:
                val = float(parts[2])
            except ValueError:
                term.writeline("Value must be numeric.")
                continue
            if param == "TEMPO":
                tempo_bpm = max(20.0, min(300.0, val))
                term.writeline(f"TEMPO = {tempo_bpm:g} BPM")
            else:
                iname = notes[0].instrument if notes else "FMBELL"
                ins = instruments[iname]
                if param in ("CARRIER", "C"):
                    ins.carrier_ratio = val
                elif param in ("MOD", "M"):
                    ins.mod_ratio = val
                elif param in ("INDEX", "PEAK", "I"):
                    ins.index_peak = val
                elif param == "ATTACK":
                    ins.attack = max(0.001, val)
                elif param == "DECAY":
                    ins.decay = max(0.005, val)
                elif param == "REVERB":
                    ins.reverb_mix = max(0.0, min(0.8, val))
                else:
                    term.writeline(f"Unknown parameter: {param}")
                    continue
                term.writeline(f"UPDATED {ins.name}.{param} = {val:g}")
        elif cmd == "NOTE" and len(parts) >= 6:
            line = " ".join(parts[1:]) + ";"
            current_text += f"\n{line}"
            tempo_bpm, notes = parse_score_text(current_text)
            term.writeline(f"ADDED NOTE ({len(notes)} total)")
        elif cmd == "CLEAR":
            current_text = f"PRECEDE;\nTEMPO {tempo_bpm:g};\nPLAY;\nFINISH;"
            tempo_bpm, notes = parse_score_text(current_text)
            term.writeline("SCORE CLEARED.")
        elif cmd == "COMPILE":
            tempo_bpm, notes = parse_score_text(current_text)
            term.writeline(f"COMPILED {len(notes)} NOTE(S) AT TEMPO {tempo_bpm:g} BPM:")
            for idx, n in enumerate(notes[:16], start=1):
                term.writeline(
                    f"  {idx:02d}: {n.instrument:<6} t={n.start_beat:5.2f} "
                    f"dur={n.dur_beats:4.2f} f={n.freq_hz:7.2f}Hz amp={n.amp:.2f}"
                )
        elif cmd == "WAVE":
            active = notes[:1] or [ScoreNote("FMBELL", 0.0, 0.5, 440.0, 0.85)]
            l_buf, _ = render_notes_to_stereo(active, tempo_bpm, instruments)
            term.writeline(format_ascii_waveform(l_buf))
        elif cmd == "SPECTRUM":
            base_hz = 440.0
            if len(parts) >= 2:
                try:
                    base_hz = parse_pitch_hz(parts[1])
                except ValueError:
                    pass
            elif notes:
                base_hz = notes[0].freq_hz
            iname = notes[0].instrument if notes else "FMBELL"
            ins = instruments.get(iname, instruments["FMBELL"])
            term.writeline(format_fm_spectrum(ins, base_hz=base_hz))
        elif cmd == "SPATIAL":
            term.writeline(format_spatial_plot(notes))
        elif cmd in ("RENDER", "PLAY"):
            target_notes = notes
            stem = current_name.lower()
            if cmd == "PLAY" and len(parts) >= 2:
                arg = parts[1].upper()
                if arg in BUILTIN_STUDIES:
                    load_target(arg)
                    target_notes = notes
                    stem = current_name.lower()
                else:
                    try:
                        hz = parse_pitch_hz(arg)
                        iname = notes[0].instrument if notes else "FMBELL"
                        target_notes = [ScoreNote(iname, 0.0, 1.5, hz, 0.85)]
                        stem = f"{iname.lower()}_{int(round(hz))}hz"
                    except ValueError:
                        term.writeline(f"Unknown pitch or study: {arg}")
                        continue
            elif len(parts) >= 2:
                stem = re.sub(r"[^a-z0-9_-]", "", parts[1].lower()) or stem

            l_buf, r_buf = render_notes_to_stereo(target_notes, tempo_bpm, instruments)
            wav_name = f"ccrma_{stem}_{int(time.time() * 1000) % 100000}.wav"
            wav_path = write_stereo_wav(fs.audio_dir / wav_name, l_buf, r_buf)
            if cmd == "RENDER":
                term.writeline(f"RENDERED WAV: {wav_path} ({len(l_buf)} stereo frames)")
            else:
                play_wav_file(wav_path, term)
        elif cmd == "SAVE" and len(parts) >= 2:
            from waits.fs import parse_file_spec
            name, ext, dst_ppn = parse_file_spec(parts[1], ppn, default_ext="SCR")
            wf = fs.write_file(name, ext, dst_ppn, current_text)
            term.writeline(f"SAVED {wf.full_name}{wf.ppn}")
        else:
            term.writeline(f"Unknown SCORE command: {raw!r} (type HELP)")


# ---------------------------------------------------------------------------
# Samson Box (SAMBOX) Simulator
# ---------------------------------------------------------------------------

def run_sambox_session(fs: WAITSFileSystem, term: Terminal, ppn: PPN) -> None:
    """Interactive Samson Box (Systems Concepts Digital Synthesizer) monitor."""
    alloc_gens = 24
    alloc_mods = 12
    patch_name = "TURENA"
    term.writeline(
        "SAMBOX — SYSTEMS CONCEPTS DIGITAL SYNTHESIZER (CCRMA, 1977)\n"
        "Hardware: 256 Generators, 128 Modifiers, 256K Delay Mem, 4x16-bit DACs."
    )
    from waits.complete import make_sambox_completer

    sambox_completer = make_sambox_completer()
    while True:
        try:
            raw = term.readline("SAMBOX> ", completer=sambox_completer).strip()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not raw:
            continue
        parts = raw.split()
        cmd = parts[0].upper()
        if cmd in ("BYE", "EXIT", "QUIT", "Q"):
            break
        if cmd in ("HELP", "?"):
            term.writeline(
                "SAMBOX COMMANDS: STATUS, LOAD <FMBELL|BRASS|TURENA|STRIA|CHORAL>,\n"
                "  ALLOC <gens> <mods>, PATCH, DAC / PLAY, BYE"
            )
        elif cmd == "STATUS":
            term.writeline(
                f"SAMBOX STATUS:\n"
                f"  ACTIVE PATCH : {patch_name}\n"
                f"  GENERATORS   : {alloc_gens}/256 IN USE ({256 - alloc_gens} FREE)\n"
                f"  MODIFIERS    : {alloc_mods}/128 IN USE ({128 - alloc_mods} FREE)\n"
                f"  DELAY MEMORY : 64K/256K WORDS (SCHROEDER REVERB)\n"
                f"  DAC CLOCK    : 22.05 KHZ STEREO/QUAD BUS ACTIVE"
            )
        elif cmd == "LOAD" and len(parts) >= 2:
            cand = parts[1].upper()
            if cand in BUILTIN_STUDIES:
                patch_name = cand
                term.writeline(f"SAMBOX LOADED MICROCODE PATCH {patch_name}")
            else:
                term.writeline(f"Unknown patch {cand!r}. Try: {', '.join(BUILTIN_STUDIES)}")
        elif cmd == "ALLOC" and len(parts) >= 3:
            try:
                g = int(parts[1])
                m = int(parts[2])
            except ValueError:
                term.writeline("Usage: ALLOC <gens 1..256> <mods 1..128>")
                continue
            if not (1 <= g <= 256 and 1 <= m <= 128):
                term.writeline("Hardware limits: 1..256 generators, 1..128 modifiers.")
                continue
            alloc_gens, alloc_mods = g, m
            term.writeline(f"ALLOCATED {alloc_gens} GENERATORS, {alloc_mods} MODIFIERS.")
        elif cmd == "PATCH":
            term.writeline(
                f"SAMBOX PATCH {patch_name}: G0..G{alloc_gens - 1} (FM/ENV) -> "
                f"M0..M{alloc_mods - 1} (SUM/REVERB) -> DAC[0..1]"
            )
        elif cmd in ("DAC", "PLAY", "RENDER"):
            tempo, notes = parse_score_text(BUILTIN_STUDIES.get(patch_name, BUILTIN_STUDIES["TURENA"]))
            l_buf, r_buf = render_notes_to_stereo(notes, tempo, INSTRUMENT_PRESETS)
            wav_path = write_stereo_wav(
                fs.audio_dir / f"sambox_{patch_name.lower()}_{int(time.time() * 1000) % 100000}.wav",
                l_buf,
                r_buf,
            )
            play_wav_file(wav_path, term)
        else:
            term.writeline(f"Unknown SAMBOX command: {raw!r}")


# ---------------------------------------------------------------------------
# Max Mathews Radio Baton & CONDUCTOR Mode
# ---------------------------------------------------------------------------

def _format_baton_plate(bx: float, by: float) -> str:
    w, h = 25, 9
    grid = [["." if (x % 4 == 0 and y % 2 == 0) else " " for x in range(w)] for y in range(h)]
    cx = int(round((bx + 1.0) * 0.5 * (w - 1)))
    cy = int(round((1.0 - (by + 1.0) * 0.5) * (h - 1)))
    cx = max(0, min(w - 1, cx))
    cy = max(0, min(h - 1, cy))
    grid[cy][cx] = "@"
    lines = ["RADIO BATON ANTENNA PLATE (X=DYN/BRIGHT, Y=TEMPO):"]
    lines.append("  +" + "-" * w + "+")
    for row in grid:
        lines.append("  |" + "".join(row) + "|")
    lines.append("  +" + "-" * w + "+")
    return "\n".join(lines)


def run_conductor_session(
    fs: WAITSFileSystem,
    term: Terminal,
    ppn: PPN,
    initial_target: Optional[str] = None,
) -> None:
    """Interactive Max Mathews Radio Baton & Conductor expressive performance mode."""
    study = (initial_target or "CHORAL").upper()
    if study not in BUILTIN_STUDIES:
        study = "CHORAL"
    base_tempo, notes = parse_score_text(BUILTIN_STUDIES[study])
    rubato = 0.35
    dyn_scale = 1.0
    bright_scale = 1.0
    baton_x = 0.0
    baton_y = 0.0

    term.writeline(
        "MAX MATHEWS CONDUCTOR & RADIO BATON MODE (STAN-M-51)\n"
        f"Score: {study} ({len(notes)} notes). Move BATON <x> <y> or type PERFORM / HELP."
    )
    from waits.complete import make_conductor_completer

    cond_completer = make_conductor_completer()
    while True:
        try:
            raw = term.readline("CONDUCTOR> ", completer=cond_completer).strip()
        except EOFError:
            break
        except WAITSInterrupt:
            term.writeline("^C")
            continue
        if not raw:
            continue
        parts = raw.split()
        cmd = parts[0].upper()

        if cmd in ("BYE", "EXIT", "QUIT", "Q"):
            break
        if cmd in ("HELP", "?"):
            term.writeline(
                "CONDUCTOR COMMANDS:\n"
                "  LOAD <study>     - CHORAL, FMBELL, BRASS, TURENA, STRIA, MUSV\n"
                "  BATON <x> <y>    - Set baton (-1..1, -1..1): X=dyn/bright, Y=tempo\n"
                "  TEMPO <bpm>      - Base tempo (20..240 BPM)\n"
                "  RUBATO <0..1>    - Expressive phrase timing curve\n"
                "  DYN <0.1..2.0>   - Amplitude scale\n"
                "  BRIGHT <0.2..2>  - FM brightness / index scale\n"
                "  SHOW             - Show Radio Baton antenna plate & current expression\n"
                "  PERFORM / PLAY   - Render conducted score to WAV & play\n"
                "  BYE              - Exit Conductor"
            )
        elif cmd == "LOAD" and len(parts) >= 2:
            cand = parts[1].upper()
            if cand in BUILTIN_STUDIES:
                study = cand
                base_tempo, notes = parse_score_text(BUILTIN_STUDIES[study])
                term.writeline(f"LOADED SCORE {study} (TEMPO {base_tempo:g})")
            else:
                term.writeline(f"Unknown score {cand!r}")
        elif cmd == "BATON" and len(parts) >= 3:
            try:
                baton_x = max(-1.0, min(1.0, float(parts[1])))
                baton_y = max(-1.0, min(1.0, float(parts[2])))
            except ValueError:
                term.writeline("Usage: BATON <x -1..1> <y -1..1>")
                continue
            dyn_scale = round(1.0 + baton_x * 0.45, 2)
            bright_scale = round(1.0 + baton_x * 0.6, 2)
            eff_tempo = round(base_tempo * (1.0 + baton_y * 0.35), 1)
            term.writeline(_format_baton_plate(baton_x, baton_y))
            term.writeline(
                f"CONDUCTOR RESPONSE: TEMPO={eff_tempo:g} BPM  DYN={dyn_scale:.2f}  "
                f"BRIGHT={bright_scale:.2f}  RUBATO={rubato:.2f}"
            )
        elif cmd == "TEMPO" and len(parts) >= 2:
            base_tempo = max(20.0, min(240.0, float(parts[1])))
            term.writeline(f"BASE TEMPO = {base_tempo:g} BPM")
        elif cmd == "RUBATO" and len(parts) >= 2:
            rubato = max(0.0, min(1.0, float(parts[1])))
            term.writeline(f"RUBATO = {rubato:.2f}")
        elif cmd == "DYN" and len(parts) >= 2:
            dyn_scale = max(0.1, min(2.0, float(parts[1])))
            term.writeline(f"DYNAMICS = {dyn_scale:.2f}")
        elif cmd == "BRIGHT" and len(parts) >= 2:
            bright_scale = max(0.2, min(2.0, float(parts[1])))
            term.writeline(f"BRIGHTNESS = {bright_scale:.2f}")
        elif cmd == "SHOW":
            eff_tempo = base_tempo * (1.0 + baton_y * 0.35)
            term.writeline(_format_baton_plate(baton_x, baton_y))
            term.writeline(
                f"SCORE={study}  TEMPO={eff_tempo:.1f} BPM  RUBATO={rubato:.2f}  "
                f"DYN={dyn_scale:.2f}  BRIGHT={bright_scale:.2f}"
            )
        elif cmd in ("PERFORM", "PLAY", "RENDER"):
            eff_tempo = max(20.0, base_tempo * (1.0 + baton_y * 0.35))
            l_buf, r_buf = render_notes_to_stereo(
                notes,
                eff_tempo,
                INSTRUMENT_PRESETS,
                rubato=rubato,
                dyn_scale=dyn_scale,
                bright_scale=bright_scale,
            )
            wav_path = write_stereo_wav(
                fs.audio_dir / f"conductor_{study.lower()}_{int(time.time() * 1000) % 100000}.wav",
                l_buf,
                r_buf,
            )
            play_wav_file(wav_path, term)
        else:
            term.writeline(f"Unknown CONDUCTOR command: {raw!r}")

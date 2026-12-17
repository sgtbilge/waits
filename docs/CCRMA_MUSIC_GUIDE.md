# CCRMA Computer Music Guide (`SCORE` / `MUS10` / `SAMBOX` / `CONDUCTOR`)

During the 1970s, **CCRMA** (Stanford's Center for Computer Research in Music and Acoustics) ran directly on SAIL's PDP-10 under WAITS before adding custom digital hardware like the **Samson Box** and later **Max Mathews's Radio Baton**. While Jon Appleton and Sydney Alonso built real-time performance hardware on Dartmouth's DTSS (leading to the Synclavier), Chowning, Leland Smith, and Mathews pioneered FM synthesis, `SCORE`/`MUS10`, and expressive computer-conducted performance at Stanford.

> **Clean-Room Note:** `waits/ccrma.py` is a zero-dependency pure-Python 3 DSP reconstruction based on published CCRMA Technical Reports (`STAN-M-1`, `STAN-M-3`, `STAN-M-5`, `STAN-M-51`) and papers by John Chowning, Leland Smith, Peter Samson, and Max Mathews.

---

## 1. `SCORE` / `MUS10` Synthesis Workstation

Launch with `SCORE [study_or_file]`, `MUS10`, `MUSIC`, or `MUSICV` from the `.` monitor prompt.

### Interactive `SCORE>` Commands

| Command | Description |
|---|---|
| `LOAD <study\|file>` | Load built-in study (`FMBELL`, `BRASS`, `TURENA`, `STRIA`, `CHORAL`, `MUSV`) or a `.SCR`/`.MUS` file from `[PRJ,PRG]`, `[MUS,JC]`, `[MUS,MVM]`, or `[MUS,LCS]` |
| `LIST` | Print the current `SCORE` source lines |
| `INS [name]` / `PATCH [name]` | Inspect instrument engine (`FM` or `ADDITIVE`), $c:m$ ratios, modulation index envelope, ADSR, and reverb mix |
| `SET <param> <val>` | Tune `CARRIER` (`C`), `MOD` (`M`), `INDEX` (`PEAK`/`I`), `ATTACK`, `DECAY`, `REVERB`, or `TEMPO` |
| `NOTE <ins> <start> <dur> <pitch> <amp>` | Append a new note event to the active score |
| `CLEAR` | Clear all notes while preserving the `PRECEDE`/`TEMPO` header |
| `COMPILE` | Parse the score and print the compiled event schedule (start time, duration, Hz, amplitude) |
| `WAVE` | Plot a time-domain ASCII oscilloscope of the opening waveform |
| `SPECTRUM [pitch]` | Plot Chowning FM Bessel sidebands $J_n(I)$ (or `MUSIC V` harmonic partials) |
| `SPATIAL` | Plot Chowning's 2D quadraphonic sound room (`1..4` speakers, `L` listener, note trajectories) |
| `RENDER [stem]` | Synthesize 22.05 kHz 16-bit stereo PCM WAV into `~/.waits/audio/` |
| `PLAY [note\|study]` | Render WAV and play audio (prints `SYNTHESIZED CCRMA AUDIO -> <path>.wav`) |
| `SAVE <file.scr>` | Save the current score text into your `[PRJ,PRG]` directory |
| `BYE` / `EXIT` | Return to the WAITS monitor |

---

## 2. `SCORE` File Syntax & Pitch/Rhythm Notation

```text
PRECEDE;
COMMENT Chowning 1973 FM Bell Study;
TEMPO 72;
PLAY;
FMBELL 0.00 2.40 C4 0.85 1.0 1.414 7.5;
FMBELL 0.80 2.40 G4 0.78 1.0 1.414 7.5;
FINISH;
```

- **Pitch formats:**
  - Note names with optional sharp/flat (`S`/`#` or `F`/`B`) and octave: `C4`, `CS5`, `F#4`, `BF3`, `EB4`.
  - Microtonal cent offsets: `F4+14C`, `A4-25C`.
  - Direct frequencies: `440` or `440HZ`.
- **Duration formats:**
  - Numeric beats (`0.75`, `2.40`).
  - Rhythmic shorthands: `W` (4 beats), `H` (2), `Q` (1), `E` (0.5), `S` (0.25), plus dotted variants (`Q.`, `H.`).
- **Optional trailing note parameters:**
  - Standard instruments: `<carrier_ratio> <mod_ratio> <peak_index> [pan]`
  - `TURENA` spatial instrument: `<pan_start> <pan_end>` (`-1.0` left to `+1.0` right)

---

## 3. Built-in Instruments (`INSTRUMENT_PRESETS`)

| Instrument | Engine | $c:m$ Ratio | Index Envelope ($I_{\text{start}} \to I_{\text{peak}} \to I_{\text{end}}$) | Character / Reference |
|---|---|---|---|---|
| `FMBELL` | `FM` | `1.0 : 1.4142` | `7.5 → 8.0 → 0.4` | Chowning 1973 inharmonic tubular bell |
| `BRASS` | `FM` | `1.0 : 1.0` | `0.4 → 5.2 → 2.2` | Dynamic harmonic brass fanfare |
| `CLARIN` | `FM` | `1.0 : 2.0` | `0.5 → 2.8 → 1.4` | Hollow odd-harmonic clarinet |
| `WOODWN` | `FM` | `1.0 : 3.0` | `0.3 → 2.4 → 1.0` | Woodwind reed timbre |
| `DRUM` | `FM` | `1.0 : 1.732` | `9.0 → 9.5 → 0.2` | Rapid-decay percussive FM |
| `SOPRAN` | `FM` | `1.0 : 1.0` | `0.8 → 3.2 → 1.6` | Vibrato vocal/soprano FM |
| `TURENA` | `FM` | `1.0 : 1.414` | `1.2 → 5.6 → 0.8` | Spatial stereo-panning FM (*Turenas* homage) |
| `STRIA` | `FM` | `1.0 : 1.6180339` | `0.6 → 4.8 → 1.1` | Golden-ratio $\phi$ FM (*Stria* homage) |
| `MUSV` | `ADDITIVE` | 8 harmonics | `[1.0, 0.62, 0.44, 0.30, ...]` | Max Mathews `MUSIC V` wavetable oscillator |

---

## 4. Samson Box (`SAMBOX`) Simulator

Peter Samson's 1977 **Systems Concepts Digital Synthesizer** gave CCRMA **256 generators**, **128 modifiers**, **256K words of delay memory**, and **4x 16-bit DAC channels**.

Launch with `SAMBOX`:

| Command | Action |
|---|---|
| `STATUS` | Show active microcode patch, generator/modifier utilization, delay memory & DAC clock |
| `LOAD <patch>` | Load `FMBELL`, `BRASS`, `TURENA`, `STRIA`, `CHORAL`, or `MUSV` |
| `ALLOC <gens> <mods>` | Allocate generators (`1..256`) and modifiers (`1..128`) |
| `PATCH` | Print generator $\to$ modifier $\to$ DAC signal-flow summary |
| `DAC` / `PLAY` / `RENDER` | Render the active Samson Box patch to stereo WAV & play |
| `BYE` | Return to WAITS monitor |

---

## 5. Max Mathews `CONDUCTOR` & Radio Baton Mode

After retiring from Bell Labs and joining CCRMA in 1987, Max Mathews developed the **Radio Baton** and **Conductor** software (`STAN-M-51`), separating score preparation from real-time expressive performance.

Launch with `CONDUCTOR [study]` or `BATON [study]` (defaults to `CHORAL`):

| Command | Action |
|---|---|
| `LOAD <study>` | Switch score (`CHORAL`, `FMBELL`, `BRASS`, `TURENA`, `STRIA`, `MUSV`) |
| `BATON <x> <y>` | Move virtual baton over the antenna plate (`-1.0..1.0`): **X** steers dynamics & FM brightness; **Y** steers tempo; prints ASCII plate cursor (`@`) |
| `TEMPO <bpm>` | Set base tempo (`20..240` BPM) |
| `RUBATO <0..1>` | Set expressive sinusoidal phrase timing curve |
| `DYN <0.1..2.0>` | Override dynamic multiplier |
| `BRIGHT <0.2..2.0>` | Override FM modulation index multiplier |
| `SHOW` | Render the Radio Baton antenna plate and current expression parameters |
| `PERFORM` / `PLAY` | Render the conducted performance to WAV & play |
| `BYE` | Return to WAITS monitor |

---

## 6. Audio Output & Playback Integration

- All WAVs are written as **22,050 Hz, 16-bit PCM stereo** `.wav` files in `~/.waits/audio/` (or `<data-dir>/audio/`).
- When `PLAY`, `DAC`, or `PERFORM` runs, the engine emits `SYNTHESIZED CCRMA AUDIO -> <abs_path>.wav`.
- In interactive CLI mode, `waits.py` plays the file using `afplay` (macOS), `aplay`, or `paplay` (Linux).
- When running inside `waits_app.py` or `WAITSTerminal.app`, `WAITS_NO_HOST_AUDIO=1` disables host CLI playback so the browser (HTML5 `Audio`) or SwiftUI (`AVAudioPlayer` + `DAC` LED) plays the synthesized audio cleanly.

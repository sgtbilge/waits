# Architecture & Developer Guide

**WAITS** is structured as a zero-dependency Python 3 clean-room core (`waits/`) paired with three presentation layers—a direct CLI (`waits.py`), a localhost HTTP/SSE browser desktop app (`waits_app.py`), and a native SwiftUI macOS terminal (`macOS/WAITSTerminal.xcodeproj`)—and is intentionally laid out so a future bare-metal PDP-10/PDP-1 emulator layer can sit cleanly beside `waits/` (mirroring `ge265/` beside `dtss/` in [`sgtbilge/dtss`](https://github.com/sgtbilge/dtss)).

---

## 1. High-Level Architecture

```mermaid
flowchart TB
    subgraph Frontends
        CLI["waits.py (CLI / POSIX TTY)"]
        Web["waits_app.py + webapp_ui.html (HTTP + SSE)"]
        Mac["WAITS Terminal.app (SwiftUI + forkpty)"]
    end

    subgraph Core["waits/ Core"]
        Mon["monitor.py (WAITS 9.18 Executive)"]
        TTY["tty.py + sail_chars.py"]
        FS["fs.py (waits_disk.json + Mail + PONY)"]
        Lib["library.py + help_docs.py"]
    end

    subgraph Subsystems
        Editor["editor.py (E Display Editor)"]
        CCRMA["ccrma.py (MUS10 / MUSIC V / SCORE / SAMBOX / CONDUCTOR)"]
        Langs["lisp16.py / sail_lang.py / pub.py"]
        Net["ballots.py (IBM 360/67 + SearchWorks)"]
        Demos["demos.py (PARRY / ADVENT / SPACEW / LIFE)"]
    end

    CLI --> Mon
    Web --> CLI
    Mac --> CLI
    Mon --> TTY
    Mon --> FS
    Mon --> Lib
    Mon --> Editor
    Mon --> CCRMA
    Mon --> Langs
    Mon --> Net
    Mon --> Demos
    CCRMA -->|16-bit stereo PCM| WAV["~/.waits/audio/*.wav"]
```

---

## 2. Module Responsibilities

| File | Responsibility |
|---|---|
| `waits.py` | CLI argument parsing (`--demo`, `--ppn`, `--baud`, `--tty`, `--no-wholine`, `--ascii`, `--live-catalog`, `--line`, `--data-dir`) and session boot |
| `waits/sail_chars.py` | 7-bit SAIL octal character table, Unicode-to-ASCII fallback translation, parser normalization |
| `waits/tty.py` | Terminal abstraction, `WAITSInterrupt`, baud-rate pacing, Data Disc wholine formatting |
| `waits/fs.py` | `PPN` parsing, `WAITSFileSystem` JSON disk persistence, `MailMessage` spool, `PONY` ledger, `export_snapshot()` / `import_snapshot()` |
| `waits/help_docs.py` | Structured `HELP` tree, `AIM-*` & `STAN-M-*` memo texts, `NEWS`, `FORTUNE` |
| `waits/editor.py` | `EEditor` form-feed page/line editor |
| `waits/library.py` | Pre-seeded SAIL/CCRMA `UserAccount`s, `.LSP`/`.SAI`/`.PUB`/`.SCR`/`.DO`/`.TXT` files, welcome mail |
| `waits/ccrma.py` | Pure-Python FM & additive DSP, Bessel $J_n(I)$, ASCII plots, WAV writer, `SCORE`, `SAMBOX`, `CONDUCTOR` |
| `waits/lisp16.py` | Stanford LISP 1.6 tokenizer, reader, evaluator, `PROG`/`DSKIN` |
| `waits/sail_lang.py` | SAIL lexer, recursive-descent parser, interpreter & LEAP triple store |
| `waits/pub.py` | PUB document compiler (headers, `.TOC`, `.SECTION`, `.FILL`/`.NOFILL`, macros) |
| `waits/ballots.py` | Offline 1979 Stanford catalog, Boolean query engine, SearchWorks JSON:API/Solr parser |
| `waits/demos.py` | `PARRY`, `ADVENT`, `SPACEW`, `LIFE` |
| `waits/monitor.py` | WAITS 9.18 `.` command dispatcher |
| `waits/webapp.py` & `webapp_ui.html` | `EmulatorBridge` (POSIX `pty` / Windows pipe), `ThreadingHTTPServer`, SSE stream, safe `/api/audio/<name>` serving |
| `macOS/Sources/` | SwiftUI terminal (`WAITSTerminalApp`, `ContentView`, `TerminalDisplayView`, `TerminalBuffer`, `KeyCaptureView`, `PTYSession`, `RetroAudioEngine`, `TerminalTheme`) |

---

## 3. CCRMA Audio Signaling Protocol

To prevent host CLI audio players (`afplay`/`aplay`) from colliding with the browser or SwiftUI audio engines:

1. Both `waits/webapp.py` and `macOS/Sources/PTYSession.swift` spawn `waits.py` with `WAITS_NO_HOST_AUDIO=1`.
2. `waits/ccrma.py` writes the rendered 16-bit stereo PCM `.wav` file into `<data_dir>/audio/` and prints:
   ```text
   SYNTHESIZED CCRMA AUDIO -> /path/to/ccrma_fmbell_12345.wav
   ```
3. **Web App (`webapp.py`):** Matches the line, validates the basename against `^[A-Za-z0-9._-]+\.wav$` with path-containment checks against `audio_dir`, emits an SSE `{type: "audio", url: "/api/audio/<filename>"}` event, and `webapp_ui.html` plays it with HTML5 `Audio` while pulsing the `DAC` LED.
4. **macOS App (`PTYSession.swift`):** Detects the marker line, calls `RetroAudioEngine.playWAV(at:)` (`AVAudioPlayer`), and pulses the `DAC` hardware LED for the track duration.

---

## 4. Disk Persistence & Future Bare-Metal Hook

`WAITSFileSystem` persists state in `~/.waits/waits_disk.json` via `export_snapshot()` and `import_snapshot()` (accounts, `[PRJ,PRG]` file map with octal protection and `e_formatted` flags, mail spool, and PONY balances). A future PDP-10/KA10/KL10 or PDP-1 hardware emulator package (e.g. `pdp10/`) can mount or synchronize directly against these JSON snapshots without altering the high-level subsystems.

---

## 5. Development, Testing & Packaging

```bash
# Run full unittest suite (zero external dependencies)
python3 -m unittest discover -s tests -v

# Generate macOS app icons & Xcode project, then build
python3 macOS/generate_icon.py
xcodegen generate --spec macOS/project.yml --project macOS
xcodebuild -project "macOS/WAITSTerminal.xcodeproj" -scheme WAITSTerminal -configuration Debug -derivedDataPath "macOS/build/DerivedData" build
```

Notice `macOS/project.yml` runs a post-build script copying `waits.py` and `waits/` into `WAITS Terminal.app/Contents/Resources/Emulator/`.

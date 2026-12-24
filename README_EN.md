# Realtime Translate Subtitles 实时翻译字幕

[简体中文](README.md) | English

A Windows desktop tool for real-time translated subtitles: it listens to your PC's audio (videos, games, meetings), transcribes speech with Whisper, translates it, and shows the result as a floating subtitle overlay.

## Features

- **Floating subtitle bar**: translucent, always-on-top, click-through (never blocks your game), draggable, auto-fades when silent
- **Simultaneous-interpreter style captions**: previous sentence + current original + current translation; unconfirmed text scrolls in dim italics while confirmed text stays rock solid
- **Automatic language detection**: Whisper recognizes ~99 languages; you can also lock the source language (zh/en/ja/ko/ru) for better speed and accuracy. An optional SenseVoice engine offers ~30x real-time recognition on CPU for zh/en/ja/ko/yue
- **Asynchronous translation** displays recognized text immediately. Previews and final translations run independently. Under sustained load, older translations may be skipped while the source sentences remain in history. Source-only mode skips translation and uses local OCR for source-only screenshots.
- **Multiple translation backends**: Youdao / LLM APIs (DeepSeek etc.) / MyMemory / Google / offline NLLB fallback, tried in priority order with automatic failover
- **Glossary (custom dictionary)**: one entry per line in the settings page as `source=target` (e.g. `原神=Genshin Impact`). The LLM API and Index-Translate receive your glossary — Youdao / Google / MyMemory / NLLB can't take a dictionary; the source terms are also used as a recognition prompt so proper nouns come out right
- **Headphone hot-swap**: follows the default output device automatically when you plug/unplug headphones
- **Audio level indicator**: the settings page shows a live level bar and a "speech detected / silent" state, so when no subtitles appear you can tell at a glance whether audio is being captured at all
- **GUI settings**: subtitle style (font/color/opacity/width/position), screenshot popup, languages, models, translation backends, log viewer — each option has a built-in explanation; UI available in Chinese and English
- **Global hotkey** (Alt+T by default, customizable to any Ctrl/Alt/Shift combo in Settings), system tray
- **Screenshot translation**: press Ctrl+Alt+R and drag-select any screen region → built-in Windows OCR → translation popup — made for manga and image text (Japanese requires the Windows Japanese language pack)
- **Auto-update**: silent update check on startup with a tray notification; in-app download (China-friendly GitHub mirrors first, GitHub direct as fallback), then automatic file replacement and restart — your config and downloaded models are preserved

## Performance in v1.5.0

Settings → Performance shows recent recognition and translation timings, skipped items, reuse and backend reliability. Times start at recognition, excluding speech and pause detection. Skipped items include superseded previews.

Custom preserves existing priorities. Speed and Quality use observed requests, including language pairs and glossary support. Free excludes the LLM API but may use other selected online services. No synthetic probes are sent.

Choose Hybrid in Recognition for SenseVoice previews on supported languages and Whisper finals. Both models may need downloading. Smart language lock uses three matching sentences to guide previews for up to 30 seconds. Whisper checks the language again on each final.

Adaptive timing, noise reduction, reduced VRAM use and idle unloading are optional. Noise reduction may affect quiet speech. Reduced VRAM mode prefers 8-bit CUDA, moves NLLB to CPU and releases models when stopped. Idle mode keeps voice detection running and may delay the first sentence on wake. Up to six final translations wait in order. During overload, older items queued for over 1.5 seconds may be skipped while the latest sentence and recognized source text are retained.

## Quick start (users)

1. Download the latest package from [Releases](../../releases) and extract it anywhere
2. Run `实时翻译字幕.exe` (Windows SmartScreen may warn on first launch — choose "Run anyway")
3. Press **Alt+T** to start listening; right-click the tray icon for settings

### First run downloads models (important)

- **Speech recognition model** (~460MB): downloaded automatically from a mirror (hf-mirror.com) on first Alt+T — keep your network connected; the subtitle bar and settings page show progress (downloading x/y MB (z%) → loading → ready)
- **Offline translation model** (~600MB): only downloaded when the local NLLB fallback is actually used
- If a download fails, the subtitle bar shows an error — check your network and press Alt+T again to resume
- Models are downloaded once and reused forever (translation itself still needs network unless you use NLLB)

## Run from source (developers)

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

With an NVIDIA GPU use `cuda`; for CPU-only, switch the device to `cpu` (compute type `int8`) in settings.

`config.yaml` is generated automatically on first run (see `config.example.yaml`).

## Build the exe yourself

```bash
.venv\Scripts\pip install -r requirements-dev.txt
build.bat
```

Output goes to `dist\实时翻译字幕\`. Note: **the project path must not contain non-ASCII characters** (Qt computes a broken plugin path otherwise). Copy the project (including `.venv`) to a plain-ASCII path before building — see README.md for the exact robocopy command.

## Check for updates

- **Automatic**: the app silently checks for updates on startup and shows a tray notification when a new version is available; click the notification to open Settings
- **Manual**: Settings → Home → About → "检查更新"
- **In-app download**: downloads via China-friendly GitHub mirrors first (ghfast.top / gh-proxy.com / ghproxy.net), falling back to GitHub direct; verifies the zip and its official sha256, then replaces files and restarts automatically, keeping your config and models

See [CHANGELOG.md](CHANGELOG.md) for per-version release notes (Chinese + English).

## Tech stack

faster-whisper (ASR) · silero VAD (speech segmentation) · PyQt5 (UI) · soundcard (loopback capture) · CTranslate2/NLLB (offline translation)

## License

MIT (see [LICENSE](LICENSE)).

**Author: [Twilight719](https://github.com/Twilight719)**. Feel free to learn from, adapt, or build upon this project — but please **credit the original author and link back to this repository** in your project's documentation (e.g. "Based on [realtime-translate-subtitles](https://github.com/Twilight719/realtime-translate-subtitles)"), and keep the copyright notice in LICENSE, as required by the MIT License.

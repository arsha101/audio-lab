# 🎧 Audio Lab

AI sound effects, stem splitting and voice/music separation in one local browser app for video editors. Output is Premiere-ready (WAV, 48 kHz, 24-bit).

> **Status: Phase 0** (app shell). The SFX generator arrives in Phase 1. See the [roadmap](#roadmap).

## Features (planned)
- **SFX Generator**: describe a sound, and an AI model (Stable Audio Open) makes variations.
  A second AI model (CLAP) checks how well each one matches your words, ranks them, and flags weak ones.
- **Stem Splitter**: song → vocals / drums / bass / other (Demucs).
- **Voice & Music Separator**: clip or video → clean voice + music (UVR models).
- **Hybrid engine**: free Colab GPU first, laptop NVIDIA GPU as automatic fallback.
- **One library** in Google Drive, with tags, search and presets.

## Requirements
Windows 10/11, an NVIDIA GPU (recommended), conda (Miniconda), and optionally Google Drive for desktop.

## Quick start
1. Double-click `setup.bat` (one time).
2. Open **Audio Lab** from the Desktop or Start menu shortcut.

Details: [docs/setup.md](docs/setup.md).

## Roadmap
| Phase | What |
|---|---|
| 0 | App shell, setup, launchers ✅ |
| 1 | SFX on the laptop GPU + AI match ranking |
| 2 | Colab engine with auto fallback |
| 3 | Library, editing, presets |
| 4 | Stem Splitter |
| 5 | Voice & Music Separator |
| 6 | Reference audio, layering, batch |
| 7 | Polish, v1.0.0 |

## Model credits and licenses
Listed here as each model is added. Generated audio is covered by each model's own license.

## License
Code: [MIT](LICENSE).

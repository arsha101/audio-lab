# 🎧 Audio Lab

[![Open the engine in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/arsha101/audio-lab/blob/main/colab/AudioLab_Engine.ipynb) [![CI](https://github.com/arsha101/audio-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/arsha101/audio-lab/actions/workflows/ci.yml)

AI sound effects, stem splitting and voice/music separation in one local browser app for video editors. Output is Premiere-ready (WAV, 48 kHz, 24-bit).

> **Status: Phase 2**: AI sound effects on Colab's free GPU first, with automatic fallback to your laptop's NVIDIA GPU. See the [roadmap](#roadmap).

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
1. Double-click `setup.bat` (one time). It installs GPU PyTorch and the AI packages (~3 GB).
2. Get a free [Hugging Face read token](https://huggingface.co/settings/tokens), accept the
   [Stable Audio Open Small license](https://huggingface.co/stabilityai/stable-audio-open-small),
   and put the token in `.env` as `HF_TOKEN=...`.
3. Open **Audio Lab** from the Desktop or Start menu shortcut. The first generation
   downloads the models (~3.3 GB, once).

## Colab first, laptop as backup
1. Open the [Audio Lab Engine notebook](https://colab.research.google.com/github/arsha101/audio-lab/blob/main/colab/AudioLab_Engine.ipynb) (badge above) in your browser, signed in to
   the **same Google account as Google Drive for desktop**.
2. First time: add your Hugging Face token in Colab's 🔑 **Secrets** panel as `HF_TOKEN`
   and accept the [Stable Audio Open 1.0 license](https://huggingface.co/stabilityai/stable-audio-open-1.0).
3. **Runtime → Run all.** After a few minutes the badge in Audio Lab turns **☁️ Colab (T4)**.

How it decides: the notebook writes `AudioLab/.engine/engine.json` (address, a random
per-session secret, heartbeat every 60 s) to your Drive. The laptop app reads it before each
job. If the file is missing, more than 3 minutes old, says "no GPU", or the health check fails,
the job runs on your laptop. A Colab job that errors or passes its timeout (~120 s for a
Balanced SFX) is redone on the laptop, and the app says why. Settings has **Auto**
(default), **Colab only** and **Laptop only**.

Security: the share link is public, but the engine rejects every request without the
session secret, which only exists in your own Drive. Engine files are never committed.

## How the SFX generator stays accurate
Each prompt is rendered several times (Fast 4, Balanced 8, Best 12). An AI judge
([CLAP](https://huggingface.co/laion/larger_clap_general)) listens to every try, scores how
well it matches your words, and keeps the best 4. Tries that sound like noise or silence
are flagged and pushed down. Output: WAV, 48 kHz, 24-bit, peak −1 dBFS, with a JSON
sidecar (prompt, seed, model, match score).

Details: [docs/setup.md](docs/setup.md).

### Why not Stable Audio 3? (tested Dec 2026)
Stable Audio 3 Small SFX (May 2026) was tested blind against the current model: same 5 prompts
(whoosh, impact, pop, riser, glitch), 8 tries each, same CLAP judge. The current model won on
CLAP score (avg 0.43 vs 0.26; SA3 failed on short whooshes and pops, only better on risers),
used half the GPU memory (1.7 vs 3.2 GB), and won the blind listening test too. Re-test when
new models appear before switching.

## Roadmap
| Phase | What |
|---|---|
| 0 | App shell, setup, launchers ✅ |
| 1 | SFX on the laptop GPU + AI match ranking ✅ |
| 2 | Colab engine with auto fallback ✅ |
| 3 | Library, editing, presets |
| 4 | Stem Splitter |
| 5 | Voice & Music Separator |
| 6 | Reference audio, layering, batch |
| 7 | Polish, v1.0.0 |

## Model credits and licenses
| Model | Used for | License |
|---|---|---|
| [Stable Audio Open Small](https://huggingface.co/stabilityai/stable-audio-open-small) (Stability AI) | generating sounds on the laptop | Stability AI Community License: free for individuals and organisations under US$1M annual revenue |
| [Stable Audio Open 1.0](https://huggingface.co/stabilityai/stable-audio-open-1.0) (Stability AI) | generating sounds on Colab (Phase 2) | Stability AI Community License |
| [T5-base](https://huggingface.co/google-t5/t5-base) (Google) | reading the prompt (inside Stable Audio) | Apache 2.0 |
| [CLAP larger_clap_general](https://huggingface.co/laion/larger_clap_general) (LAION) | judging prompt match | Apache 2.0 |

Code uses [stable-audio-tools](https://github.com/Stability-AI/stable-audio-tools) (MIT).
Generated audio is covered by each model's own license. Read it before commercial use.
Model weights and generated audio are never committed to this repo.

## License
© 2026 arsha101. Shared under [CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/). The full text is in [LICENSE](LICENSE).

- **You can** use Audio Lab for anything, including paid work.
- **You can** share it, if you keep the copyright note, give credit and link to the license.
- **You can't** share a changed version of it.

The AI models have their own licenses, listed above.

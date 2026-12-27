# CLAUDE.md — Audio Lab

Read this first, then read `PLAN.md` (the full spec) before writing any code.

## What this project is
**Audio Lab** is a personal audio toolkit for a video editor (Varsha), built as a
local browser app. It has three tools:

1. **SFX Generator** — describe a sound in words → get original sound effects (built FIRST)
2. **Stem Splitter** — song → vocals / drums / bass / other
3. **Voice & Music Separator** — clip → clean voice + background music

It runs on a **hybrid engine**: Google Colab (free GPU) first, with automatic
fallback to the laptop's own NVIDIA GPU when Colab is busy or not running.
All output goes to one shared library in Google Drive so both engines see it.

## About the owner
- Varsha: 3rd-year CSE (Data Science) student and video editor (Premiere Pro).
- Comfortable with code, but explain *why* behind major decisions in 1–2 lines.
- Main goal: a tool she actually uses daily in editing — speed and reliability
  over cleverness.

## Her machine
- **Windows 11, x64, NVIDIA GPU.** Exact model/VRAM unknown —
  **run `nvidia-smi` first** and report GPU name + VRAM before choosing models.
- **Conda is installed** (`~/.conda` exists) → use a conda env named `audiolab`
  (Python 3.11) unless there's a good reason not to; say why if you deviate.
- **Google Drive for desktop is installed.** Find the Drive mount (usually
  `G:\My Drive`) and confirm the path with her before writing to it.
- Projects live in `C:\Users\<user>\claude projects\` — create the repo there
  as `audio-lab`.
- Premiere Pro is the target editor: export WAV, 48 kHz, 24-bit.

## How to work
- **Start in plan mode.** Propose the Phase 0 + Phase 1 plan from `PLAN.md`,
  wait for approval, then build.
- Build **one phase at a time**. At the end of each phase: run it, show her how
  to test it, and wait for her OK before the next phase.
- **Ask before** installing anything large (PyTorch, model downloads > 1 GB),
  creating the GitHub repo, or pushing.
- Model names, licenses and library APIs in `PLAN.md` were written from
  research in Dec 2026 — **verify each one is current before using it**, and
  tell her if something changed.
- Prefer simple, well-maintained libraries. No paid APIs, no API keys required
  to use the app (a free Hugging Face token for gated model downloads is OK —
  explain how to get one).
- Keep Windows in mind: paths with spaces (`claude projects`), `.bat` launchers,
  CUDA builds of PyTorch.

## GitHub
- **Public repo** named `audio-lab` under her account. Use the GitHub CLI
  (`gh`); get her username with `gh api user --jq .login`. If `gh` isn't
  installed or logged in, walk her through `gh auth login`.
- Because it's public: **never commit secrets** (`.env`, HF tokens, engine
  secrets, `engine.json`), model weights, or generated audio. Check
  `git status` before every commit.
- Small, clear commits per feature. CC BY-ND 4.0 license for the code; list each model's
  own license in the README.
- Required repo files: README.md, LICENSE, .gitignore, requirements /
  environment.yml, .env.example, CHANGELOG.md, docs/, tests/, Colab notebook,
  Windows launcher (`run.bat`) and setup script (`setup.bat`).

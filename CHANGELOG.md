# Changelog

## [Unreleased]
### Changed
- License changed from MIT to CC BY-ND 4.0.

### Fixed
- A click inside the launcher window no longer freezes Audio Lab (Windows "QuickEdit"
  selection is switched off for that window).

### Added
- Phase 2: Colab engine (`colab/AudioLab_Engine.ipynb`) running Stable Audio Open 1.0
  on Colab's GPU behind a Gradio share link; per-session secret, `engine.json` heartbeat on
  Google Drive; laptop picks Colab first and falls back automatically (not running, stale,
  no GPU, unhealthy, error or timeout) and says why in the badge. Settings: Auto / Colab only /
  Laptop only (saved in `user_settings.json`, git-ignored).
- Phase 1: AI SFX generator on the laptop GPU (Stable Audio Open Small via
  stable-audio-tools), CLAP judge that ranks tries by prompt match and flags noise,
  Premiere-ready export (48 kHz / 24-bit WAV + JSON sidecar), blue SFX tab with
  examples, accuracy levels, save, regenerate and open-folder; logs in `logs/`.
- `setup.bat` installs CUDA PyTorch 2.11 (cu130) and a lean AI package set;
  `constraints.txt` keeps CPU PyTorch from replacing it.
- Decodes only the requested seconds (peak GPU memory 2.1 GB -> 1.5 GB).
- Warns in the SFX tab when another program is keeping the GPU busy or has
  taken most of its memory (generation then takes minutes instead of seconds).
- Measured on an RTX 3050 Laptop (4 GB): model load 35 s once per start,
  then 8 tries + AI judging in ~12 s.
- Phase 0: project scaffold, blue Gradio app with SFX / Stems / Separate / Library /
  Settings tabs, laptop GPU badge, `setup.bat`, `run.bat`, desktop + Start menu
  shortcuts, CPU-only tests and CI.

# Changelog

## [Unreleased]
### Added
- Phase 1: AI SFX generator on the laptop GPU (Stable Audio Open Small via
  stable-audio-tools), CLAP judge that ranks tries by prompt match and flags noise,
  Premiere-ready export (48 kHz / 24-bit WAV + JSON sidecar), blue SFX tab with
  examples, accuracy levels, save, regenerate and open-folder; logs in `logs/`.
- `setup.bat` installs CUDA PyTorch 2.11 (cu130) and a lean AI package set;
  `constraints.txt` keeps CPU PyTorch from replacing it.
- Phase 0: project scaffold, blue Gradio app with SFX / Stems / Separate / Library /
  Settings tabs, laptop GPU badge, `setup.bat`, `run.bat`, desktop + Start menu
  shortcuts, CPU-only tests and CI.

# Architecture

- `audiolab/core/` — processing shared by the laptop and Colab engines (GPU detection; SFX, stems, separation from later phases).
- `audiolab/engine/` — picks where a job runs: Colab first, laptop fallback (Phase 2).
- `audiolab/library/` — sidecar JSON per file, search, presets (Phase 3).
- `audiolab/ui/` — the Gradio app.
- `audiolab/config.py` — `.env` and library location. Drive is only written to once
  `AUDIOLAB_DRIVE_PATH` is set; auto-detection only suggests a path.

# Architecture

- `audiolab/core/` — processing shared by the laptop and Colab engines (GPU detection; SFX, stems, separation from later phases).
- `audiolab/engine/` — where jobs run:
  - `status.py` engine.json read/write (atomic), `selector.py` the Colab-or-laptop rules,
  - `server.py` secret-protected Gradio API + heartbeat (runs in Colab),
  - `colab_client.py` laptop-side client, `dispatch.py` Colab first → laptop fallback,
  - `colab_main.py` everything the notebook runs (tested; the notebook stays thin).
- `audiolab/library/` — sidecar JSON per file, search, presets (Phase 3).
- `audiolab/ui/` — the Gradio app.
- `audiolab/config.py` — `.env` and library location. Drive is only written to once
  `AUDIOLAB_DRIVE_PATH` is set; auto-detection only suggests a path.

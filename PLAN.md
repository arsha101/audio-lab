# Audio Lab — Build Plan

A local browser app for a video editor: generate custom sound effects, split
songs into stems, and separate voice from music. Runs on Google Colab's free
GPU first, falls back to the laptop's NVIDIA GPU automatically.

> Verify every model name, license and library API below before using it.
> This plan reflects research from Dec 2026; things may have moved.

---

## 1. Goals

- **No limits, no subscriptions, no paid APIs.** Open-source models only.
- **Fast enough to use mid-edit.** A sound effect should feel like a 1–2 minute
  task, not a 10-minute one.
- **Premiere-ready output.** WAV, 48 kHz, 24-bit, sensibly named, tagged.
- **One library** in Google Drive shared by both engines.
- **A portfolio-quality public repo**: clean README, setup that works first
  time, tests for the non-AI parts.

## 2. Tech stack (suggested — justify any change)

| Part | Choice | Why |
|---|---|---|
| Language | Python 3.11 (conda env `audiolab`) | Every audio model is Python |
| UI | Gradio (runs in browser, tabs, audio players built in) | Same UI code works locally and in Colab |
| SFX model (primary) | Stable Audio Open 1.0 via `diffusers` `StableAudioPipeline` | Best open text-to-SFX quality; free for small creators (Stability AI Community License — verify terms) |
| SFX model (light) | Stable Audio Open Small (if VRAM is low) | Smaller and faster on modest GPUs |
| Stems | Demucs (`htdemucs`, optional `htdemucs_6s` for guitar/piano) | Strong, free, well known |
| Voice/music | `audio-separator` package (UVR models, e.g. RoFormer/MDX vocal models) | Same models as Ultimate Vocal Remover, best quality for dialogue |
| Audio FX | `pedalboard` (pitch, reverb, fades), `pyloudnorm` (loudness), `soundfile` | Reliable, fast |
| Video audio | `ffmpeg` | Extract audio from video, remux |
| Remote calls | `gradio_client` | Laptop app calls the Colab engine's API |

Note: the Stable Audio Open 1.0 repo on Hugging Face is gated. Varsha will need
a **free** HF account + read token, and must accept the model license once.
Store the token in `.env` (never commit it).

## 3. Architecture: hybrid engine (Colab first → laptop backup)

```
 Laptop: Audio Lab app (Gradio UI, always the main screen)
        │
        ├─ 1. Is the Colab engine alive?  (read engine.json from Drive)
        │        ├─ heartbeat < 3 min old?
        │        ├─ health check OK + GPU present?
        │        └─ yes → send job to Colab → result saved to Drive library
        │
        └─ 2. Otherwise → run the same job on the laptop GPU
                 (also if the Colab job errors or exceeds its timeout)
```

### Colab engine (`colab/AudioLab_Engine.ipynb`)
- One "Run all" notebook. Steps: mount Drive → check GPU → install deps →
  load models → start the engine API → write status file.
- If **no GPU is assigned**, it must say so clearly and write
  `status: "no_gpu"` instead of starting (so the laptop falls back).
- Writes `AudioLab/.engine/engine.json` to Drive:
  `{url, secret, gpu_name, started_at, heartbeat_at, status}`; a background
  thread updates `heartbeat_at` every ~60 s.
- Public tunnel: Gradio share link or a Cloudflare quick tunnel — pick the more
  reliable one and explain the choice.
- **Security (public repo + public tunnel URL):** generate a random secret per
  session, store it only in `engine.json` (on her Drive), and reject any request
  without it.
- Saves outputs straight into the Drive library.
- Add an "Open in Colab" badge to the README.

### Laptop engine
- Same processing code as Colab (shared `audiolab/core/` package — no
  duplicated logic).
- Models load lazily on first use and stay cached; show download progress the
  first time.
- Chooses model size from detected VRAM.

### Engine selection rules
- Show the engine in the UI: `☁️ Colab (T4)` / `🖥️ Laptop (Colab not running)` /
  `🖥️ Laptop (Colab busy)`.
- Per-job timeout on Colab (configurable, default ~120 s for SFX); on timeout or
  error → retry once locally and say why.
- Settings toggle: **Auto (default)** / Colab only / Laptop only.

## 4. Shared library (Google Drive)

```
<Drive>/AudioLab/
├── library/
│   ├── sfx/<category>/<slug>_<id>.wav   + .json sidecar
│   ├── stems/<song-name>/vocals.wav, drums.wav, bass.wav, other.wav
│   └── separated/<clip-name>/voice.wav, music.wav
├── presets.json
└── .engine/engine.json        (git-ignored concept; never in repo)
```

- **Sidecar JSON per file** (prompt, negative prompt, seed, model, engine,
  duration, tags, created_at, settings). Don't use SQLite on a synced Drive
  folder — sync conflicts. Build the search index by scanning sidecars.
- Drive path is configurable in Settings; detect `G:\My Drive` by default and
  confirm with Varsha.
- Local cache/fallback folder if Drive is unavailable, synced later.

## 5. Features

### Tool 1 — SFX Generator (Phase 1–3)
**Generate**
- Text prompt + optional negative prompt (e.g. "music, voices").
- Duration (0.5–30 s, default 2 s), number of variations (default 4), seed
  (random or fixed), quality steps (fast / balanced / best).
- Results shown as a grid of players; pick → save to library.

**Edit before saving**
- Trim start/end, fade in/out, pitch shift, speed, reverb amount,
  normalize (peak −1 dBFS default; optional LUFS target), make seamless loop.
- "Regenerate similar" (same prompt, new seed).

**Library & presets**
- Tag, rename, favourite, search by text/tag, play, delete.
- **Presets**: save a prompt + settings as a named preset
  (e.g. "my scene-change whoosh", "caption pop") for consistent channel sound.
- "Open folder" / drag-ready file path for Premiere.

**Later (Phase 6)**
- **Reference audio**: upload a sound → generate variations of it
  (StableAudioPipeline supports an initial audio input — verify).
- **Layering**: combine 2–3 sounds (e.g. whoosh + bass hit) with offsets and
  volume, export as one file.
- **Batch**: a list of prompts → generate all overnight.

### Tool 2 — Stem Splitter (Phase 4)
- Drop one song or a whole folder (batch).
- Choose 4-stem or 6-stem model; choose output format (WAV 48k/24-bit default).
- Show progress per file; save to `library/stems/<song>/`.

### Tool 3 — Voice & Music Separator (Phase 5)
- Input: audio **or video** (extract audio with ffmpeg).
- Output: `voice.wav` + `music.wav`; optional cleanup pass (de-reverb/denoise
  model if available).
- Option: export a video copy with music removed (remux) for quick previews.

### App-wide
- Tabs: **SFX · Stems · Separate · Library · Settings**.
- Engine status badge always visible.
- Clear, friendly error messages (no raw tracebacks in the UI; full logs in
  `logs/`).
- `run.bat` double-click launcher that activates the env and opens the browser.

## 6. Build phases (stop and demo after each)

| Phase | Deliverable | Done when |
|---|---|---|
| **0. Setup** | Repo scaffold, conda env, `nvidia-smi` check, CUDA PyTorch, `setup.bat`, `run.bat`, empty Gradio app with tabs, GitHub repo created + first push | `run.bat` opens the app; repo is live on GitHub |
| **1. SFX on laptop** | Text → 4 variations on the local GPU, save WAV 48k/24-bit | She generates a usable whoosh and drops it into Premiere |
| **2. Colab engine** | Notebook, engine.json heartbeat, secret, auto fallback | Colab running → jobs go there; Colab closed → laptop; badge shows why |
| **3. Library + edit + presets** | Sidecars, search, tags, trim/fade/pitch/reverb/loop, presets | She finds and reuses a saved sound in under 10 s |
| **4. Stem Splitter** | Demucs, batch folder, both engines | A song splits into 4 stems in the library |
| **5. Voice/Music Separator** | audio-separator, video input, both engines | A talking clip with music gives clean voice + music |
| **6. Extras** | Reference audio, layering, batch prompts | — |
| **7. Polish** | README screenshots/GIF, docs, tests green, v1.0.0 release tag | Repo looks portfolio-ready |

## 7. Repo structure (suggested)

```
audio-lab/
├── audiolab/
│   ├── core/          # sfx.py, stems.py, separate.py, postfx.py, models.py
│   ├── engine/        # selector.py, colab_client.py, local.py
│   ├── library/       # store.py, sidecar.py, presets.py, search.py
│   ├── ui/            # app.py, tabs/
│   └── config.py
├── colab/AudioLab_Engine.ipynb
├── tests/             # engine selection, library, postfx (synthetic audio, no model downloads)
├── docs/              # setup.md, usage.md, troubleshooting.md, architecture.md
├── .github/workflows/ci.yml   # lint + tests (CPU only, no models)
├── environment.yml / requirements.txt
├── .env.example       # HF_TOKEN=, AUDIOLAB_DRIVE_PATH=
├── .gitignore         # .env, models/, outputs/, logs/, *.wav, engine.json, __pycache__
├── setup.bat  run.bat
├── README.md  LICENSE (CC BY-ND 4.0)  CHANGELOG.md
```

## 8. README must include
- One-line pitch + screenshot/GIF of the app.
- Features list (the three tools, hybrid engine, library).
- Requirements (Windows, NVIDIA GPU recommended, conda, Google Drive for desktop).
- Quick start: `setup.bat` → add HF token → `run.bat`.
- Colab: "Open in Colab" badge + how the auto-fallback works.
- Using sounds in Premiere Pro.
- Troubleshooting (CUDA not detected, Colab gave no GPU, Drive path, model
  download/gated access).
- **Model credits and licenses** (Stable Audio Open, Demucs, UVR models) and a
  note that generated audio's usage follows each model's license.
- Roadmap (remaining phases) and CC BY-ND 4.0 license.

## 9. Testing
- Unit tests for: engine selection (stale heartbeat, no GPU, timeout → local),
  sidecar read/write, search, presets, post-FX on synthetic sine waves.
- A manual test checklist in `docs/` for model-based features.
- CI runs CPU-only tests; never downloads models.

## 10. Out of scope (for now)
- Training or fine-tuning models.
- Cloning copyrighted sounds or music.
- Direct Premiere Pro plugin (maybe later — she has a Premiere MCP bridge set up).

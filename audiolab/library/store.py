"""Save sounds as Premiere-ready WAVs with a JSON sidecar next to each."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import soundfile as sf

from audiolab.core.postfx import TARGET_SR

CATEGORIES = [
    "whoosh",
    "impact",
    "riser",
    "pop",
    "transition",
    "glitch",
    "ui",
    "foley",
    "ambience",
    "nature",
    "other",
]
_KEYWORDS = {
    "whoosh": ("whoosh", "swish", "swoosh", "woosh", "swipe"),
    "impact": ("impact", "hit", "boom", "punch", "slam", "thud", "bang", "explosion"),
    "riser": ("riser", "rise", "build", "tension", "swell"),
    "pop": ("pop", "bubble", "click", "blip"),
    "transition": ("transition", "scene change", "swipe"),
    "glitch": ("glitch", "digital", "static", "stutter"),
    "ui": ("ui", "notification", "button", "ding", "chime", "beep"),
    "foley": ("footstep", "door", "cloth", "paper", "glass", "keyboard", "typing"),
    "ambience": ("ambience", "ambient", "room tone", "crowd", "city", "cafe"),
    "nature": ("rain", "wind", "thunder", "bird", "water", "ocean", "fire", "forest"),
}


def guess_category(prompt: str) -> str:
    text = prompt.lower()
    for category, words in _KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(w)}", text) for w in words):
            return category
    return "other"


def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].rstrip("-") or "sound"


def save_sound(audio: np.ndarray, folder: Path, name: str, meta: dict, sr: int = TARGET_SR) -> Path:
    """Write ``<folder>/<slug>_<id>.wav`` (24-bit PCM) and a matching ``.json``."""
    folder.mkdir(parents=True, exist_ok=True)
    sound_id = uuid.uuid4().hex[:8]
    path = folder / f"{slugify(name)}_{sound_id}.wav"
    sf.write(path, np.clip(audio, -1.0, 1.0), sr, subtype="PCM_24")
    sidecar = {
        "id": sound_id,
        "file": path.name,
        "sample_rate": sr,
        "bit_depth": 24,
        "duration": round(len(audio) / sr, 3),
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        **meta,
    }
    path.with_suffix(".json").write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
    return path


def read_sidecar(wav_path: Path) -> dict:
    return json.loads(Path(wav_path).with_suffix(".json").read_text(encoding="utf-8"))

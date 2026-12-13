"""Settings: where the library lives and what .env says.

The Google Drive library is only used once ``AUDIOLAB_DRIVE_PATH`` is set in
``.env``. Auto-detection merely *suggests* a path, so the app never writes to
Drive before the owner has confirmed it.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

LIBRARY_FOLDER = "AudioLab"
DRIVE_LETTERS = "GHIJKLMNOPQRSTUVWXYZ"


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_env(path: Path | None = None) -> None:
    """Load ``.env`` into ``os.environ`` (missing file or package is fine)."""
    # Windows without Developer Mode can't symlink; HF's cache still works, just warns.
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    # Hugging Face's Xet transfer stalled on this connection; plain HTTP resumes reliably.
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "30")
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(path or repo_root() / ".env", override=False)


def drive_candidates() -> list[Path]:
    """Where Google Drive for desktop usually mounts "My Drive" on Windows."""
    return [Path(f"{letter}:/My Drive") for letter in DRIVE_LETTERS]


def suggest_drive_path(candidates: Iterable[Path] | None = None) -> Path | None:
    """First existing "My Drive" folder, or None if Drive is not mounted."""
    for cand in drive_candidates() if candidates is None else candidates:
        if cand.is_dir():
            return cand
    return None


@dataclass(frozen=True)
class Settings:
    library_root: Path
    using_drive: bool
    suggested_drive: Path | None
    hf_token_set: bool
    drive_problem: str | None = None

    @property
    def sfx_dir(self) -> Path:
        return self.library_root / "library" / "sfx"

    @property
    def stems_dir(self) -> Path:
        return self.library_root / "library" / "stems"

    @property
    def separated_dir(self) -> Path:
        return self.library_root / "library" / "separated"

    @property
    def engine_dir(self) -> Path:
        return self.library_root / ".engine"


def get_settings(
    env: Mapping[str, str] | None = None, candidates: Iterable[Path] | None = None
) -> Settings:
    env = os.environ if env is None else env
    drive = env.get("AUDIOLAB_DRIVE_PATH", "").strip().strip('"')
    problem = None
    if drive and "://" in drive:
        problem = "AUDIOLAB_DRIVE_PATH holds a web link, not a folder, so it is ignored."
    elif drive and not Path(drive).is_dir():
        problem = f"AUDIOLAB_DRIVE_PATH folder not found ({drive}), so it is ignored."
    if drive and problem is None:
        root, using_drive = Path(drive) / LIBRARY_FOLDER, True
    else:
        root, using_drive = repo_root() / "local_library", False
    return Settings(
        library_root=root,
        using_drive=using_drive,
        suggested_drive=suggest_drive_path(candidates),
        hf_token_set=env.get("HF_TOKEN", "").strip().startswith("hf_"),
        drive_problem=problem,
    )


def ensure_library(settings: Settings) -> None:
    for folder in (settings.sfx_dir, settings.stems_dir, settings.separated_dir):
        folder.mkdir(parents=True, exist_ok=True)


USER_SETTINGS_FILE = "user_settings.json"  # git-ignored; per-machine choices


def load_user_settings(path: Path | None = None) -> dict:
    try:
        return json.loads((path or repo_root() / USER_SETTINGS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_user_setting(key: str, value, path: Path | None = None) -> None:
    path = path or repo_root() / USER_SETTINGS_FILE
    data = load_user_settings(path)
    data[key] = value
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def engine_mode() -> str:
    mode = load_user_settings().get("engine_mode", "auto")
    return mode if mode in ("auto", "colab", "laptop") else "auto"

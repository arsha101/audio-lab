"""The Colab engine's status file (``AudioLab/.engine/engine.json`` on Drive).

Colab writes it; the laptop reads it to decide where a job runs. It holds the
session's secret, so it lives only on the owner's Drive and is never committed.
"""

from __future__ import annotations

import json
import os
import secrets
import tempfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

ENGINE_FILE = "engine.json"
STALE_AFTER_SECONDS = 180  # Colab writes a heartbeat every ~60 s

# status values
STARTING = "starting"
READY = "ready"
NO_GPU = "no_gpu"
STOPPED = "stopped"
ERROR = "error"


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def new_secret() -> str:
    return secrets.token_urlsafe(32)


@dataclass
class EngineStatus:
    status: str
    url: str = ""
    secret: str = ""
    gpu_name: str = ""
    model: str = ""
    started_at: str = ""
    heartbeat_at: str = ""
    message: str = ""

    def age_seconds(self, now: datetime | None = None) -> float | None:
        if not self.heartbeat_at:
            return None
        try:
            beat = datetime.fromisoformat(self.heartbeat_at)
        except ValueError:
            return None
        return ((now or datetime.now(UTC)) - beat).total_seconds()


def read_status(engine_dir: Path) -> EngineStatus | None:
    path = Path(engine_dir) / ENGINE_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    known = EngineStatus.__dataclass_fields__
    return EngineStatus(**{k: str(v) for k, v in data.items() if k in known})


def write_status(engine_dir: Path, status: EngineStatus) -> None:
    """Atomic write so a half-written file is never read (Drive syncs whole files)."""
    engine_dir = Path(engine_dir)
    engine_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=engine_dir, prefix=".engine-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(asdict(status), f, indent=2)
    os.replace(tmp, engine_dir / ENGINE_FILE)

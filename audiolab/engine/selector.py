"""Decide where a job runs: Colab first, laptop as the automatic fallback."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from audiolab.engine.status import NO_GPU, READY, STALE_AFTER_SECONDS, STARTING, EngineStatus

AUTO = "auto"
COLAB_ONLY = "colab"
LAPTOP_ONLY = "laptop"
MODES = (AUTO, COLAB_ONLY, LAPTOP_ONLY)


@dataclass(frozen=True)
class Choice:
    engine: str  # "colab" or "laptop"
    reason: str  # plain English, shown in the badge
    status: EngineStatus | None = None

    @property
    def badge(self) -> str:
        if self.engine == "colab":
            gpu = (self.status.gpu_name or "GPU").replace("Tesla ", "") if self.status else "GPU"
            return f"☁️ Colab ({gpu})"
        return f"🖥️ Laptop ({self.reason})" if self.reason else "🖥️ Laptop"


class ColabUnavailable(RuntimeError):
    """Raised in Colab-only mode when Colab can't take the job."""


def colab_problem(status: EngineStatus | None, now: datetime | None = None) -> str | None:
    """Why the Colab engine can't take jobs, or None if it looks ready."""
    if status is None:
        return "Colab not running"
    if status.status == NO_GPU:
        return "Colab gave no GPU"
    if status.status == STARTING:
        return "Colab still starting"
    if status.status != READY or not status.url or not status.secret:
        return "Colab not running"
    age = status.age_seconds(now)
    if age is None or age > STALE_AFTER_SECONDS:
        return "Colab not running"  # notebook closed or disconnected: heartbeat stopped
    return None


def choose(
    mode: str,
    status: EngineStatus | None,
    healthy: bool | None = None,
    now: datetime | None = None,
) -> Choice:
    """Pick the engine. ``healthy`` is the result of a live health check (None = not run)."""
    if mode == LAPTOP_ONLY:
        return Choice("laptop", "Laptop only mode")
    problem = colab_problem(status, now)
    if problem is None and healthy is False:
        problem = "Colab not answering"
    if problem is None:
        return Choice("colab", "", status)
    if mode == COLAB_ONLY:
        raise ColabUnavailable(f"{problem}. Start the Colab notebook, or switch to Auto.")
    return Choice("laptop", problem, status)

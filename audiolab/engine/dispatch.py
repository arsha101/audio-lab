"""Run an SFX job where the selector says: Colab first, laptop as backup."""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable

from audiolab.config import Settings
from audiolab.core.sfx import ACCURACY_CANDIDATES, SfxGenerator, SfxRequest, SfxResult
from audiolab.engine.colab_client import ColabEngine, ColabError
from audiolab.engine.selector import COLAB_ONLY, Choice, ColabUnavailable, choose
from audiolab.engine.status import read_status

log = logging.getLogger(__name__)

HEALTH_CACHE_SECONDS = 30


def colab_timeout(req: SfxRequest, base: float | None = None) -> float:
    """Per-job Colab timeout: ~120 s for a Balanced SFX, more for bigger jobs."""
    base = base if base is not None else float(os.environ.get("AUDIOLAB_COLAB_TIMEOUT", "120"))
    tries = ACCURACY_CANDIDATES.get(req.accuracy, 8)
    return base * max(1.0, tries / 8) * max(1.0, req.seconds / 10)


class SfxDispatcher:
    def __init__(
        self,
        settings: Settings,
        local: Callable[[], SfxGenerator],
        mode: Callable[[], str],
        remote_factory=ColabEngine,
        read=read_status,
    ):
        self.settings = settings
        self.local = local
        self.mode = mode
        self.remote_factory = remote_factory
        self.read = read
        self._health: tuple[str, bool, float] | None = None  # (url, ok, checked_at)

    def _status(self):
        return self.read(self.settings.engine_dir) if self.settings.using_drive else None

    def peek(self) -> Choice:
        """Quick guess for the badge (reads engine.json, no network call)."""
        if not self.settings.using_drive and self.mode() != "laptop":
            return Choice("laptop", "Google Drive not set up")
        try:
            return choose(self.mode(), self._status())
        except ColabUnavailable as err:
            return Choice("laptop", str(err).split(".")[0])

    def _healthy(self, engine: ColabEngine) -> bool:
        url = engine.status.url
        if self._health and self._health[0] == url:
            if time.monotonic() - self._health[2] < HEALTH_CACHE_SECONDS:
                return self._health[1]
        ok = engine.health()
        self._health = (url, ok, time.monotonic())
        return ok

    def pick(self) -> tuple[Choice, ColabEngine | None]:
        status = self._status()
        if not self.settings.using_drive and self.mode() != "laptop":
            if self.mode() == COLAB_ONLY:
                raise ColabUnavailable("Google Drive is not set up, so Colab can't be found.")
            return Choice("laptop", "Google Drive not set up"), None
        first = choose(self.mode(), status)  # raises in Colab-only mode
        if first.engine != "colab":
            return first, None
        engine = self.remote_factory(status)
        choice = choose(self.mode(), status, healthy=self._healthy(engine))
        return choice, engine if choice.engine == "colab" else None

    def generate(self, req: SfxRequest, progress=None) -> tuple[list[SfxResult], Choice, str]:
        report = progress or (lambda f, m: None)
        report(0.02, "Checking the Colab engine…")
        choice, engine = self.pick()
        if engine is not None:
            timeout = colab_timeout(req)
            report(0.1, f"Generating on Colab ({choice.status.gpu_name})…")
            try:
                return engine.generate_sfx(req, timeout), choice, ""
            except ColabError as err:
                log.warning("Colab job failed: %s", err)
                self._health = None
                if self.mode() == COLAB_ONLY:
                    raise ColabUnavailable(f"Colab {err}.") from err
                choice = Choice("laptop", "Colab busy" if "longer" in str(err) else "Colab error")
                note = f"Colab {err}, so this was made on your laptop instead."
                return self.local().generate(req, report), choice, note
        return self.local().generate(req, report), choice, ""

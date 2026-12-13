"""Laptop-side client for the Colab engine API."""

from __future__ import annotations

import json
import tempfile
import threading
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path

import numpy as np
import soundfile as sf

from audiolab.core import judge
from audiolab.core.sfx import SfxRequest, SfxResult
from audiolab.engine.status import EngineStatus

CONNECT_TIMEOUT = 15

_clients: dict[str, object] = {}
_lock = threading.Lock()


class ColabError(RuntimeError):
    """Colab could not finish the job (error, timeout or connection problem)."""


def _client_for(url: str):
    with _lock:
        if url not in _clients:
            from gradio_client import Client

            download_dir = Path(tempfile.gettempdir()) / "audiolab-colab"
            import httpx

            # Only connecting is time-limited here. A job's progress stream can stay quiet
            # for a long time; the per-job timeout in generate_sfx bounds it instead.
            timeout = httpx.Timeout(CONNECT_TIMEOUT, read=None)
            _clients[url] = Client(
                url,
                verbose=False,
                download_files=str(download_dir),
                httpx_kwargs={"timeout": timeout},
            )
        return _clients[url]


def _file_path(item) -> str:
    return item if isinstance(item, str) else item.get("path") or item.get("name")


def results_from_files(paths: list, metas: list[dict]) -> list[SfxResult]:
    results = []
    for item, meta in zip(paths, metas, strict=True):
        audio, _sr = sf.read(_file_path(item), dtype="float32", always_2d=True)
        verdict = judge.Verdict(
            float(meta.get("match_score", 0.0)),
            float(meta.get("noise_score", 0.0)),
            meta.get("match_label", "good match"),
        )
        meta = {k: v for k, v in meta.items() if k != "noise_score"}
        results.append(SfxResult(np.asarray(audio), int(meta.get("seed", 0)), verdict, meta))
    return results


class ColabEngine:
    def __init__(self, status: EngineStatus, client=None):
        self.status = status
        self._client = client

    def client(self):
        if self._client is None:
            self._client = _client_for(self.status.url)
        return self._client

    def health(self, timeout: float = CONNECT_TIMEOUT) -> bool:
        try:
            job = self.client().submit(self.status.secret, api_name="/health")
            return bool(json.loads(job.result(timeout=timeout)).get("ok"))
        except Exception:  # noqa: BLE001 - any failure means "not healthy"
            return False

    def generate_sfx(self, req: SfxRequest, timeout: float) -> list[SfxResult]:
        try:
            job = self.client().submit(
                self.status.secret,
                req.prompt,
                req.negative_prompt,
                req.seconds,
                req.accuracy,
                req.seed or 0,
                req.variations,
                api_name="/sfx",
            )
        except Exception as err:  # noqa: BLE001
            raise ColabError(f"could not reach Colab ({type(err).__name__})") from err
        try:
            paths, meta_json = job.result(timeout=timeout)
        except (FutureTimeout, TimeoutError) as err:
            job.cancel()
            raise ColabError(f"took longer than {timeout:.0f} s") from err
        except Exception as err:  # noqa: BLE001 - remote error message
            raise ColabError(f"failed ({str(err)[:120] or type(err).__name__})") from err
        return results_from_files(paths, json.loads(meta_json))

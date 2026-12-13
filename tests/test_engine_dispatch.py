from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from audiolab.config import Settings
from audiolab.core import judge
from audiolab.core.sfx import SfxRequest, SfxResult
from audiolab.engine.colab_client import ColabError, results_from_files
from audiolab.engine.dispatch import SfxDispatcher, colab_timeout
from audiolab.engine.selector import ColabUnavailable
from audiolab.engine.server import check_secret, results_to_files
from audiolab.engine.status import EngineStatus


def fresh_status(state="ready"):
    return EngineStatus(
        status=state,
        url="https://x.gradio.live",
        secret="k",
        gpu_name="Tesla T4",
        heartbeat_at=(datetime.now(UTC) - timedelta(seconds=20)).isoformat(),
    )


def settings(tmp_path, drive=True):
    return Settings(tmp_path / "AudioLab", drive, None, True)


def result(engine):
    audio = np.zeros((4800, 2), np.float32)
    return SfxResult(audio, 1, judge.verdict(0.4, 0.0), {"engine": engine, "seed": 1})


class FakeLocal:
    calls = 0

    def generate(self, req, progress=None):
        FakeLocal.calls += 1
        return [result("laptop")]


class FakeRemote:
    healthy = True
    fail: Exception | None = None

    def __init__(self, status):
        self.status = status

    def health(self):
        return FakeRemote.healthy

    def generate_sfx(self, req, timeout):
        if FakeRemote.fail:
            raise FakeRemote.fail
        return [result("colab")]


@pytest.fixture(autouse=True)
def reset():
    FakeLocal.calls, FakeRemote.healthy, FakeRemote.fail = 0, True, None


def make(tmp_path, status, mode="auto", drive=True):
    return SfxDispatcher(
        settings(tmp_path, drive),
        local=FakeLocal,
        mode=lambda: mode,
        remote_factory=FakeRemote,
        read=lambda _d: status,
    )


REQ = SfxRequest("whoosh")


def test_colab_first(tmp_path):
    results, choice, note = make(tmp_path, fresh_status()).generate(REQ)
    assert results[0].meta["engine"] == "colab" and choice.engine == "colab" and note == ""
    assert FakeLocal.calls == 0


def test_no_colab_runs_on_laptop(tmp_path):
    results, choice, _ = make(tmp_path, None).generate(REQ)
    assert results[0].meta["engine"] == "laptop" and choice.reason == "Colab not running"


def test_colab_timeout_retries_locally_and_says_why(tmp_path):
    FakeRemote.fail = ColabError("took longer than 120 s")
    results, choice, note = make(tmp_path, fresh_status()).generate(REQ)
    assert results[0].meta["engine"] == "laptop" and choice.reason == "Colab busy"
    assert "120 s" in note and "laptop" in note


def test_colab_error_in_colab_only_mode_is_reported(tmp_path):
    FakeRemote.fail = ColabError("failed (boom)")
    with pytest.raises(ColabUnavailable, match="boom"):
        make(tmp_path, fresh_status(), mode="colab").generate(REQ)
    assert FakeLocal.calls == 0


def test_unhealthy_colab_falls_back(tmp_path):
    FakeRemote.healthy = False
    _, choice, _ = make(tmp_path, fresh_status()).generate(REQ)
    assert choice.reason == "Colab not answering"


def test_without_drive_colab_cannot_be_found(tmp_path):
    d = make(tmp_path, fresh_status(), drive=False)
    assert d.peek().reason == "Google Drive not set up"
    assert d.generate(REQ)[1].engine == "laptop"


def test_peek_and_badge(tmp_path):
    assert make(tmp_path, fresh_status()).peek().badge == "☁️ Colab (T4)"
    assert make(tmp_path, fresh_status("no_gpu")).peek().badge == "🖥️ Laptop (Colab gave no GPU)"


def test_timeout_scales_with_job_size():
    assert colab_timeout(SfxRequest("x", accuracy="balanced", seconds=2), base=120) == 120
    assert colab_timeout(SfxRequest("x", accuracy="best", seconds=2), base=120) == 180
    assert colab_timeout(SfxRequest("x", accuracy="balanced", seconds=30), base=120) == 360


def test_secret_check():
    assert check_secret("abc", "abc")
    assert not check_secret("abd", "abc") and not check_secret("", "abc")
    assert not check_secret("", "")


def test_results_survive_the_round_trip(tmp_path):
    t = np.linspace(0, 1, 48_000, dtype=np.float32)
    audio = np.stack([np.sin(2 * np.pi * 440 * t)] * 2, axis=1) * 0.5
    original = SfxResult(
        audio,
        7,
        judge.verdict(0.5, 0.1),
        {"seed": 7, "match_score": 0.5, "match_label": "great match"},
    )
    paths, metas = results_to_files([original], tmp_path)
    back = results_from_files(paths, metas)[0]
    assert np.allclose(back.audio, audio, atol=1e-6)  # float WAV is lossless
    assert back.seed == 7 and back.verdict.label == "great match"
    assert back.verdict.noise_score == pytest.approx(0.1)


def test_heartbeat_publishes_immediately_and_stops(tmp_path):
    import threading

    from audiolab.engine.server import start_heartbeat
    from audiolab.engine.status import read_status

    stop = threading.Event()
    t = start_heartbeat(tmp_path, EngineStatus(status="ready", url="u", secret="s"), stop, 0.05)
    assert read_status(tmp_path).heartbeat_at  # written before start_heartbeat returned
    stop.set()
    t.join(timeout=2)
    assert not t.is_alive()

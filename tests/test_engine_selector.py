from datetime import UTC, datetime, timedelta

import pytest

from audiolab.engine import selector
from audiolab.engine.status import EngineStatus, read_status, write_status

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


def status(state="ready", age=30, url="https://x.gradio.live", secret="s3cret"):
    beat = (NOW - timedelta(seconds=age)).isoformat()
    return EngineStatus(
        status=state, url=url, secret=secret, gpu_name="Tesla T4", heartbeat_at=beat
    )


def test_ready_colab_is_first_choice():
    c = selector.choose("auto", status(), healthy=True, now=NOW)
    assert c.engine == "colab" and c.badge == "☁️ Colab (T4)"


@pytest.mark.parametrize(
    ("st", "reason"),
    [
        (None, "Colab not running"),
        (status(age=600), "Colab not running"),  # stale heartbeat: notebook closed
        (status(state="no_gpu"), "Colab gave no GPU"),
        (status(state="starting"), "Colab still starting"),
        (status(state="stopped"), "Colab not running"),
        (status(url=""), "Colab not running"),
        (status(secret=""), "Colab not running"),
    ],
)
def test_auto_falls_back_to_laptop_with_reason(st, reason):
    c = selector.choose("auto", st, now=NOW)
    assert c.engine == "laptop" and c.reason == reason
    assert c.badge == f"🖥️ Laptop ({reason})"


def test_failed_health_check_falls_back():
    c = selector.choose("auto", status(), healthy=False, now=NOW)
    assert (c.engine, c.reason) == ("laptop", "Colab not answering")


def test_laptop_only_ignores_colab():
    assert selector.choose("laptop", status(), healthy=True, now=NOW).engine == "laptop"


def test_colab_only_raises_instead_of_falling_back():
    with pytest.raises(selector.ColabUnavailable, match="Colab gave no GPU"):
        selector.choose("colab", status(state="no_gpu"), now=NOW)
    assert selector.choose("colab", status(), healthy=True, now=NOW).engine == "colab"


def test_status_file_round_trip(tmp_path):
    assert read_status(tmp_path) is None
    write_status(tmp_path, status())
    back = read_status(tmp_path)
    assert back.secret == "s3cret" and back.gpu_name == "Tesla T4"
    assert not list(tmp_path.glob("*.tmp"))  # atomic write leaves no temp files
    (tmp_path / "engine.json").write_text("{half written", encoding="utf-8")
    assert read_status(tmp_path) is None

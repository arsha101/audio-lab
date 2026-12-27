import base64
import json

import pytest

from audiolab.engine.link import BadCode, make_code, read_code
from audiolab.engine.status import EngineStatus

STATUS = EngineStatus(
    status="ready",
    url="https://abc123.gradio.live",
    secret="s-ecret_1",
    gpu_name="Tesla T4",
    model="m/x",
)


def test_round_trip():
    back = read_code(make_code(STATUS))
    assert (back.url, back.secret, back.gpu_name, back.model) == (
        STATUS.url,
        STATUS.secret,
        "Tesla T4",
        "m/x",
    )
    assert back.status == "ready" and back.heartbeat_at and back.started_at


def test_messy_paste_still_works():
    code = make_code(STATUS)
    assert read_code(f"  {code[:40]}\n {code[40:]} \r\n").secret == "s-ecret_1"


@pytest.mark.parametrize("text", ["", None, "hello", "https://abc123.gradio.live", "AUDIOLAB-"])
def test_not_a_code(text):
    with pytest.raises(BadCode):
        read_code(text)


def test_cut_off_code_says_so():
    with pytest.raises(BadCode, match="missing"):
        read_code(make_code(STATUS)[:-20])


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example",
        "https://gradio.live.evil.example",
        "http://abc.gradio.live",
        "https://evil.example/x.gradio.live",
        "https://x.gradio.live@evil.example",
        "",
    ],
)
def test_only_engine_addresses_are_accepted(url):
    with pytest.raises(BadCode, match="point to"):
        read_code(make_code(EngineStatus(status="ready", url=url, secret="s")))


@pytest.mark.parametrize("data", [[1], "x", None, {"u": "https://a.gradio.live"}])
def test_odd_contents_are_rejected(data):
    body = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    with pytest.raises(BadCode):
        read_code("AUDIOLAB-" + body)

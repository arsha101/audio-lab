import sys
import threading
import types

import pytest

from audiolab.engine import colab_main
from audiolab.engine.status import EngineStatus, read_status, write_status


def fake_torch(monkeypatch, cuda: bool):
    props = types.SimpleNamespace(name="Tesla T4", total_memory=15 * 1024**3)
    cuda_mod = types.SimpleNamespace(
        is_available=lambda: cuda, get_device_properties=lambda i: props
    )
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(cuda=cuda_mod))


def test_no_gpu_publishes_status_and_stops(tmp_path, monkeypatch):
    fake_torch(monkeypatch, cuda=False)
    with pytest.raises(SystemExit, match="NO GPU"):
        colab_main.check_gpu(tmp_path)
    assert read_status(tmp_path).status == "no_gpu"


def test_gpu_found(tmp_path, monkeypatch):
    fake_torch(monkeypatch, cuda=True)
    name, vram = colab_main.check_gpu(tmp_path)
    assert name == "Tesla T4" and round(vram) == 15
    assert read_status(tmp_path) is None  # nothing published yet


def test_stop_clears_secret(tmp_path):
    write_status(tmp_path, EngineStatus(status="ready", url="u", secret="s"))
    stop = threading.Event()
    stop.set()
    colab_main.keep_alive(tmp_path, stop, report_every=0.01)
    st = read_status(tmp_path)
    assert st.status == "stopped" and st.secret == ""


def test_engine_dir_without_drive(tmp_path):
    assert colab_main.engine_dir(tmp_path / "not-mounted") == colab_main.NO_DRIVE_DIR


def test_last_step_shows_the_connection_code(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(colab_main, "_code", "AUDIOLAB-abc")
    stop = threading.Event()
    stop.set()
    colab_main.keep_alive(tmp_path, stop, report_every=0.01)
    assert "AUDIOLAB-abc" in capsys.readouterr().out
    assert "AUDIOLAB-abc</textarea>" in colab_main.code_html("AUDIOLAB-abc")


def test_engine_dir_layout(tmp_path):
    assert colab_main.engine_dir(tmp_path) == tmp_path / "AudioLab" / ".engine"

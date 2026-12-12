import socket

import pytest

from audiolab.ui import app as ui


def test_port_helpers():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        busy = s.getsockname()[1]
        assert not ui.port_is_free("127.0.0.1", busy)
    assert ui.port_is_free("127.0.0.1", ui.free_port("127.0.0.1"))
    assert ui.url_for("0.0.0.0", 7870) == "http://127.0.0.1:7870/"


def test_not_running_on_free_port():
    assert not ui.is_running("127.0.0.1", ui.free_port("127.0.0.1"))


def test_build_app_is_blue():
    pytest.importorskip("gradio")
    app = ui.build_app()
    assert app.audiolab_theme.primary_500 == "#3b82f6"  # Gradio blue-500
    assert "#2563eb" in ui.CSS

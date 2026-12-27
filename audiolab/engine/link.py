"""The connection code: one line that tells the laptop where the Colab engine is.

Colab shows it and the owner pastes it into Audio Lab, so the two need not share
a Google Drive account. It contains the session's secret: treat it like a
password. It stops working when the Colab session ends.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
from urllib.parse import urlparse

from audiolab.engine.status import READY, EngineStatus, now_iso

PREFIX = "AUDIOLAB-"
SHARE_DOMAIN = ".gradio.live"
_FIELDS = {"u": "url", "s": "secret", "g": "gpu_name", "m": "model"}


class BadCode(ValueError):
    """The pasted text is not a usable connection code (message is for the user)."""


def is_engine_url(url: str) -> bool:
    """Only Gradio share links (or this computer, for testing) are accepted."""
    try:
        parts = urlparse(url)
        host = parts.hostname or ""
    except ValueError:
        return False
    if parts.scheme == "https" and host.endswith(SHARE_DOMAIN):
        return True
    return parts.scheme == "http" and host in ("127.0.0.1", "localhost")


def make_code(status: EngineStatus) -> str:
    data = {short: getattr(status, name) for short, name in _FIELDS.items()}
    raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return PREFIX + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def read_code(text: str) -> EngineStatus:
    """Turn pasted text into an engine status, forgiving extra spaces and line breaks."""
    text = re.sub(r"\s+", "", text or "")
    if not text:
        raise BadCode("Paste the connection code from Colab first.")
    found = re.search(re.escape(PREFIX) + r"([A-Za-z0-9_-]+)", text)
    if not found:
        raise BadCode(f"That isn't a connection code. It starts with {PREFIX}")
    body = found.group(1)
    try:
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        values = {name: str(data.get(short) or "") for short, name in _FIELDS.items()}
    except (binascii.Error, ValueError, AttributeError) as err:
        raise BadCode("Part of the code is missing. Copy the whole code again.") from err
    if not values["secret"] or not is_engine_url(values["url"]):
        raise BadCode("This code doesn't point to an Audio Lab engine. Copy it again from Colab.")
    now = now_iso()
    return EngineStatus(status=READY, started_at=now, heartbeat_at=now, **values)

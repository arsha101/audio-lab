import numpy as np
import pytest

from audiolab.core import postfx


def sine(sr=44_100, seconds=1.0, freq=440.0, amp=0.5, channels=2):
    t = np.arange(round(sr * seconds)) / sr
    mono = (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    return np.stack([mono] * channels, axis=1)


def test_resample_to_48k_keeps_length_and_pitch():
    out = postfx.resample(sine(), 44_100)
    assert out.shape == (48_000, 2)
    spectrum = np.abs(np.fft.rfft(out[:, 0]))
    assert abs(np.argmax(spectrum) * 48_000 / len(out) - 440) < 2


def test_trim_and_fades():
    audio = postfx.trim(sine(sr=48_000), 48_000, 0.5)
    assert len(audio) == 24_000
    faded = postfx.fade(np.ones((1000, 1), np.float32), 1000, fade_in=0.1, fade_out=0.1)
    assert faded[0, 0] == 0 and faded[-1, 0] == 0 and faded[500, 0] == 1


def test_normalize_peak():
    out = postfx.normalize_peak(sine(amp=0.1), -1.0)
    assert postfx.peak_dbfs(out) == pytest.approx(-1.0, abs=0.01)
    silent = np.zeros((10, 2), np.float32)
    assert np.array_equal(postfx.normalize_peak(silent), silent)
    assert postfx.is_silent(silent)


def test_finish_for_premiere():
    out = postfx.finish_for_premiere(sine(seconds=12), 44_100, 2.0)
    assert out.shape == (96_000, 2)
    assert postfx.peak_dbfs(out) == pytest.approx(-1.0, abs=0.05)
    assert abs(out[0, 0]) < 1e-3  # fade-in removes clicks

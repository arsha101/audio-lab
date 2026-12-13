"""Audio clean-up that needs no AI: resample, trim, fades, loudness.

Audio arrays are float32, shape (samples, channels).
"""

from __future__ import annotations

from math import gcd

import numpy as np

TARGET_SR = 48_000  # Premiere-friendly


def as_2d(audio: np.ndarray) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    return audio[:, None] if audio.ndim == 1 else audio


def resample(audio: np.ndarray, sr_in: int, sr_out: int = TARGET_SR) -> np.ndarray:
    audio = as_2d(audio)
    if sr_in == sr_out:
        return audio
    from scipy.signal import resample_poly

    g = gcd(sr_in, sr_out)
    return resample_poly(audio, sr_out // g, sr_in // g, axis=0).astype(np.float32)


def trim(audio: np.ndarray, sr: int, seconds: float) -> np.ndarray:
    return as_2d(audio)[: max(1, round(seconds * sr))]


def fade(audio: np.ndarray, sr: int, fade_in: float = 0.0, fade_out: float = 0.0) -> np.ndarray:
    audio = as_2d(audio).copy()
    n = len(audio)
    for seconds, at_start in ((fade_in, True), (fade_out, False)):
        k = min(n, round(seconds * sr))
        if k <= 0:
            continue
        ramp = np.linspace(0.0, 1.0, k, dtype=np.float32)[:, None]
        if at_start:
            audio[:k] *= ramp
        else:
            audio[n - k :] *= ramp[::-1]
    return audio


def peak_dbfs(audio: np.ndarray) -> float:
    peak = float(np.max(np.abs(audio))) if np.size(audio) else 0.0
    return -np.inf if peak == 0 else 20 * np.log10(peak)


def normalize_peak(audio: np.ndarray, target_dbfs: float = -1.0) -> np.ndarray:
    audio = as_2d(audio)
    current = peak_dbfs(audio)
    if not np.isfinite(current):
        return audio
    return (audio * 10 ** ((target_dbfs - current) / 20)).astype(np.float32)


def is_silent(audio: np.ndarray, threshold_dbfs: float = -50.0) -> bool:
    return peak_dbfs(audio) < threshold_dbfs


def finish_for_premiere(
    audio: np.ndarray, sr: int, seconds: float, peak_target: float = -1.0
) -> np.ndarray:
    """Model output -> 48 kHz, exact length, click-free edges, peak-normalized."""
    out = resample(audio, sr, TARGET_SR)
    out = trim(out, TARGET_SR, seconds)
    out = fade(out, TARGET_SR, fade_in=0.003, fade_out=0.01)
    return normalize_peak(out, peak_target)

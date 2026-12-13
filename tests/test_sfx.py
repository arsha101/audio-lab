import numpy as np
import pytest

from audiolab.core import judge
from audiolab.core.models import SFX_MODELS, friendly_download_error
from audiolab.core.sfx import (
    SfxGenerator,
    SfxRequest,
    candidate_seeds,
    clamp_seconds,
    decode_frames,
)


def fake_renderer(prompt, negative, seconds, seed):
    """Seed-dependent tone at the model's 44.1 kHz; seed 0 renders silence."""
    sr = 44_100
    t = np.arange(round(sr * 11)) / sr
    tone = 0.0 if seed == 0 else 0.3 * np.sin(2 * np.pi * (200 + seed) * t)
    return np.stack([tone, tone], axis=1).astype(np.float32), sr


def fake_scorer(prompt, clips):
    # Pretend higher-pitched candidates match better; the third one is "noise".
    return [(0.1 * i, 0.9 if i == 2 else 0.0) for i in range(len(clips))]


def make_gen():
    return SfxGenerator(
        "stable-audio-open-small", "cpu", renderer=fake_renderer, scorer=fake_scorer
    )


def test_balanced_generates_8_and_keeps_best_4():
    results = make_gen().generate(SfxRequest("fast whoosh", seconds=2, seed=1))
    assert len(results) == 4
    assert all(r.audio.shape == (96_000, 2) for r in results)  # 2 s at 48 kHz
    scores = [r.verdict.score for r in results]
    assert scores == sorted(scores, reverse=True)
    assert all(r.verdict.ok for r in results)  # the noisy candidate was dropped
    assert results[0].seed == 8 and results[0].meta["candidates"] == 8


def test_fixed_seed_is_reproducible():
    a = make_gen().generate(SfxRequest("pop", seed=42, accuracy="fast"))
    b = make_gen().generate(SfxRequest("pop", seed=42, accuracy="fast"))
    assert [r.seed for r in a] == [r.seed for r in b]


def test_empty_prompt_rejected():
    with pytest.raises(ValueError):
        make_gen().generate(SfxRequest("   "))


def test_progress_reported():
    calls = []
    make_gen().generate(SfxRequest("hit", accuracy="fast", seed=3), lambda f, m: calls.append(f))
    assert calls[-1] == 1.0 and calls == sorted(calls)


def test_seeds_and_clamping():
    assert candidate_seeds(10, 3) == [10, 11, 12]
    assert len(set(candidate_seeds(None, 5))) == 5
    small = SFX_MODELS["stable-audio-open-small"]
    assert clamp_seconds(30, small) == 11.0 and clamp_seconds(0.1, small) == 0.5


def test_verdict_labels():
    assert judge.verdict(0.5, 0.1).label == "great match"
    assert judge.verdict(0.3, 0.1).label == "good match"
    assert judge.verdict(0.1, 0.0).label == "weak match"
    assert judge.verdict(0.3, 0.4).label == "sounds like noise"
    assert judge.verdict(0.6, 0.0, silent=True).label == "sounds like noise"


def test_rank_puts_usable_first():
    vs = [judge.verdict(0.9, 0.95), judge.verdict(0.3, 0.0), judge.verdict(0.5, 0.0)]
    ranked = judge.rank(["noisy", "ok", "best"], vs, keep=2)
    assert [item for item, _ in ranked] == ["best", "ok"]


def test_friendly_errors():
    class GatedRepoError(Exception):
        pass

    msg = str(friendly_download_error(GatedRepoError("x"), "stabilityai/stable-audio-open-small"))
    assert "HF_TOKEN" in msg and "accept the license" in msg


def test_decode_only_needed_frames():
    # 2 s at 44.1 kHz with 2048x downsampling = 44 frames + 8 margin, never above available
    assert decode_frames(2.0, 44_100, 2048, 256) == 52
    assert decode_frames(11.0, 44_100, 2048, 256) == 245
    assert decode_frames(30.0, 44_100, 2048, 256) == 256

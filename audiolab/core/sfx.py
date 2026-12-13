"""Text -> sound effects: generate candidates, AI-check them, keep the best.

Accuracy comes from over-generating: "balanced" makes 8 candidates and the
CLAP judge keeps the 4 that best match the prompt (flagging noisy ones).
The renderer and scorer are injectable so tests run without any model.
"""

from __future__ import annotations

import logging
import math
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from audiolab.core import judge, postfx
from audiolab.core.models import SFX_MODELS, SfxModelSpec

log = logging.getLogger(__name__)

ACCURACY_CANDIDATES = {"fast": 4, "balanced": 8, "best": 12}
MIN_SECONDS = 0.5

Renderer = Callable[[str, str, float, int], tuple[np.ndarray, int]]
Scorer = Callable[[str, list[np.ndarray]], list[tuple[float, float]]]
Progress = Callable[[float, str], None]


@dataclass
class SfxRequest:
    prompt: str
    negative_prompt: str = ""
    seconds: float = 2.0
    variations: int = 4
    accuracy: str = "balanced"
    seed: int | None = None  # None = random


@dataclass
class SfxResult:
    audio: np.ndarray  # (samples, channels) at 48 kHz, peak -1 dBFS
    seed: int
    verdict: judge.Verdict
    meta: dict = field(default_factory=dict)


def candidate_seeds(seed: int | None, count: int) -> list[int]:
    base = random.randrange(0, 2**31) if seed is None else int(seed)
    return [(base + i) % (2**32 - 1) for i in range(count)]


def clamp_seconds(seconds: float, spec: SfxModelSpec) -> float:
    return float(min(max(seconds, MIN_SECONDS), spec.max_seconds))


DECODE_MARGIN_FRAMES = 8  # ~0.37 s of extra latent context past the cut


def decode_frames(seconds: float, sr: int, ratio: int, available: int) -> int:
    """Latent frames to decode for ``seconds`` of audio, plus a safety margin."""
    return min(available, math.ceil(seconds * sr / ratio) + DECODE_MARGIN_FRAMES)


def stable_audio_renderer(spec: SfxModelSpec, device: str) -> Renderer:
    """Renderer backed by stable-audio-tools (loads the model on first call)."""

    def render(prompt: str, negative: str, seconds: float, seed: int):
        import torch
        from stable_audio_tools.inference.generation import generate_diffusion_cond

        from audiolab.core.models import load_sfx_model

        model, config = load_sfx_model(spec.key, device)
        sr = config["sample_rate"]
        sample_size = config["sample_size"]
        if not spec.full_window:
            block = model.pretransform.downsampling_ratio if model.pretransform else 1
            sample_size = min(sample_size, math.ceil(seconds * sr / block) * block)
        cond = [{"prompt": prompt, "seconds_start": 0, "seconds_total": seconds}]
        neg = None
        if negative.strip() and spec.uses_negative_prompt:
            neg = [{"prompt": negative, "seconds_start": 0, "seconds_total": seconds}]
        latents = generate_diffusion_cond(
            model,
            steps=spec.steps,
            cfg_scale=spec.cfg_scale,
            conditioning=cond,
            negative_conditioning=neg,
            sample_size=sample_size,
            sampler_type=spec.sampler,
            seed=seed,
            device=device,
            return_latents=True,
            **spec.sampler_kwargs,
        )
        # Decode only the requested seconds (+ a margin so the decoder has context at
        # the cut). Decoding the full 12 s window used ~1 GB more GPU memory.
        vae = model.pretransform
        frames = decode_frames(seconds, sr, vae.downsampling_ratio, latents.shape[-1])
        dtype = next(vae.parameters()).dtype
        with torch.inference_mode():
            out = vae.decode(latents[..., :frames].to(dtype))
        audio = out[0].float().cpu().numpy().T  # (samples, channels)
        del latents, out
        if device == "cuda":
            torch.cuda.empty_cache()
        return np.nan_to_num(audio), sr

    return render


class SfxGenerator:
    def __init__(
        self,
        model_key: str,
        device: str,
        engine: str = "laptop",
        renderer: Renderer | None = None,
        scorer: Scorer | None = None,
        judge_device: str = "cpu",  # laptop: keep the GPU for generation; Colab: "cuda"
    ):
        self.spec = SFX_MODELS[model_key]
        self.device = device
        self.engine = engine
        self.render = renderer or stable_audio_renderer(self.spec, device)
        self.score = scorer or (
            lambda prompt, clips: judge.clap_scores(prompt, clips, judge_device)
        )

    def generate(self, req: SfxRequest, progress: Progress | None = None) -> list[SfxResult]:
        report = progress or (lambda f, m: None)
        prompt = req.prompt.strip()
        if not prompt:
            raise ValueError("Describe the sound first, e.g. 'fast cinematic whoosh'.")
        seconds = clamp_seconds(req.seconds, self.spec)
        count = max(ACCURACY_CANDIDATES.get(req.accuracy, 8), req.variations)
        seeds = candidate_seeds(req.seed, count)

        started = time.perf_counter()
        clips = []
        for i, seed in enumerate(seeds):
            report(0.05 + 0.8 * i / count, f"Generating sound {i + 1} of {count}…")
            raw, sr = self.render(prompt, req.negative_prompt, seconds, seed)
            clips.append(postfx.finish_for_premiere(raw, sr, seconds))
        gen_seconds = time.perf_counter() - started

        report(0.88, "AI is checking which sounds match your words…")
        scores = self.score(prompt, clips)
        verdicts = [
            judge.verdict(s, n, silent=postfx.is_silent(c))
            for (s, n), c in zip(scores, clips, strict=True)
        ]
        best = judge.rank(list(zip(seeds, clips, strict=True)), verdicts, req.variations)
        report(1.0, "Done")
        log.info("Generated %d candidates in %.1fs for %r", count, gen_seconds, prompt)

        return [
            SfxResult(
                audio=clip,
                seed=seed,
                verdict=v,
                meta={
                    "prompt": prompt,
                    "negative_prompt": req.negative_prompt
                    if self.spec.uses_negative_prompt
                    else "",
                    "seed": seed,
                    "model": self.spec.repo,
                    "engine": self.engine,
                    "seconds": seconds,
                    "accuracy": req.accuracy,
                    "candidates": count,
                    "match_score": v.score,
                    "match_label": v.label,
                    "generate_seconds": round(gen_seconds, 1),
                },
            )
            for (seed, clip), v in best
        ]

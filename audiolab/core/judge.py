"""AI quality check: does each sound actually match the prompt?

CLAP maps audio and text into the same space; the cosine similarity between a
sound and its prompt says how well they match. Each sound is also compared with
"random noise"/"silence" descriptions so noisy or empty results get flagged.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

CLAP_SR = 48_000
NOISE_TEXTS = ["random static white noise hiss", "silence"]
WEAK_MATCH = 0.25  # below this the sound probably isn't what was asked for


@dataclass(frozen=True)
class Verdict:
    score: float  # prompt match, about -1..1 (higher is better)
    noise_score: float  # best match against the noise/silence descriptions
    label: str  # "great match" / "good match" / "weak match" / "sounds like noise"

    @property
    def ok(self) -> bool:
        return self.label in ("great match", "good match")


def verdict(score: float, noise_score: float, silent: bool = False) -> Verdict:
    if silent:
        label = "sounds like noise"  # near-silent output is just as useless
    elif noise_score > score:
        label = "sounds like noise"
    elif score >= 0.45:
        label = "great match"
    elif score >= WEAK_MATCH:
        label = "good match"
    else:
        label = "weak match"
    return Verdict(round(float(score), 3), round(float(noise_score), 3), label)


def rank(items: list, verdicts: list[Verdict], keep: int) -> list[tuple[object, Verdict]]:
    """Best first: usable sounds before flagged ones, then by match score."""
    pairs = sorted(
        zip(items, verdicts, strict=True), key=lambda p: (p[1].ok, p[1].score), reverse=True
    )
    return pairs[:keep]


def _embedding(output):
    import torch

    tensor = output if isinstance(output, torch.Tensor) else output.pooler_output
    return torch.nn.functional.normalize(tensor, dim=-1)


def clap_scores(
    prompt: str, clips_48k: list[np.ndarray], device: str = "cpu"
) -> list[tuple[float, float]]:
    """(prompt score, noise score) per clip. Clips are (samples, channels) at 48 kHz."""
    import torch

    from audiolab.core.models import load_clap

    model, processor = load_clap(device)
    mono = [np.asarray(c, np.float32).mean(axis=1) if np.ndim(c) == 2 else c for c in clips_48k]
    with torch.inference_mode():
        text_in = processor.tokenizer([prompt, *NOISE_TEXTS], padding=True, return_tensors="pt")
        audio_in = processor.feature_extractor(mono, sampling_rate=CLAP_SR, return_tensors="pt")
        text = _embedding(model.get_text_features(**text_in.to(device)))
        audio = _embedding(model.get_audio_features(**audio_in.to(device)))
        sims = (audio @ text.T).cpu().numpy()
    return [(float(row[0]), float(row[1:].max())) for row in sims]

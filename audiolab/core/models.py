"""Which AI models Audio Lab uses, and loading them once (lazily, cached)."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class SfxModelSpec:
    key: str
    repo: str
    label: str
    max_seconds: float
    cfg_scale: float
    sampler: str
    steps: int
    uses_negative_prompt: bool
    full_window: bool  # render the model's full length, then trim
    sampler_kwargs: dict = field(default_factory=dict)


SFX_MODELS = {
    # Distilled for few steps (8, "pingpong" sampler, no guidance) per its model card.
    "stable-audio-open-small": SfxModelSpec(
        key="stable-audio-open-small",
        repo="stabilityai/stable-audio-open-small",
        label="Stable Audio Open Small",
        max_seconds=11.0,
        cfg_scale=1.0,
        sampler="pingpong",
        steps=8,
        uses_negative_prompt=False,
        full_window=True,
    ),
    # Full model (Colab / big GPUs); settings from its model card.
    "stable-audio-open-1.0": SfxModelSpec(
        key="stable-audio-open-1.0",
        repo="stabilityai/stable-audio-open-1.0",
        label="Stable Audio Open 1.0",
        max_seconds=47.0,
        cfg_scale=7.0,
        sampler="dpmpp-3m-sde",
        steps=100,
        uses_negative_prompt=True,
        full_window=False,
        sampler_kwargs={"sigma_min": 0.3, "sigma_max": 500},
    ),
}

CLAP_REPO = "laion/larger_clap_general"  # trained on general sound, not just music

_lock = threading.Lock()
_cache: dict[str, object] = {}


class ModelAccessError(RuntimeError):
    """The model could not be downloaded (token, license or network)."""


def friendly_download_error(err: Exception, repo: str) -> ModelAccessError:
    name = type(err).__name__
    url = f"https://huggingface.co/{repo}"
    if (
        name in ("GatedRepoError", "LocalTokenNotFoundError")
        or "401" in str(err)
        or "403" in str(err)
    ):
        return ModelAccessError(
            f"Hugging Face would not let Audio Lab download {repo}. Open {url}, accept the "
            "license, and put your read token in .env as HF_TOKEN=..., then restart Audio Lab."
        )
    if "connect" in str(err).lower() or name in ("ConnectionError", "OfflineModeIsEnabled"):
        return ModelAccessError(
            f"Could not reach Hugging Face to download {repo}. Check the internet."
        )
    return ModelAccessError(f"Could not load {repo}: {err}")


def is_sfx_loaded(key: str, device: str) -> bool:
    return f"sfx:{key}:{device}" in _cache


def load_sfx_model(key: str, device: str):
    """Return (model, model_config), downloading the first time."""
    cache_key = f"sfx:{key}:{device}"
    with _lock:
        if cache_key in _cache:
            return _cache[cache_key]
        spec = SFX_MODELS[key]
        log.info("Loading %s on %s", spec.repo, device)
        try:
            from stable_audio_tools import get_pretrained_model

            model, config = get_pretrained_model(spec.repo)
        except Exception as err:  # noqa: BLE001 - turned into a readable message
            log.exception("Model load failed")
            raise friendly_download_error(err, spec.repo) from err
        model = model.to(device).eval().requires_grad_(False)
        if device == "cuda":
            # Half precision for the diffusion model and decoder halves their memory.
            # (stable-audio-tools already loads its T5 text encoder in fp16.)
            model.model.half()
            if model.pretransform is not None:
                model.pretransform.half()
        _cache[cache_key] = (model, config)
        return _cache[cache_key]


def load_clap(device: str = "cpu"):
    cache_key = f"clap:{device}"
    with _lock:
        if cache_key in _cache:
            return _cache[cache_key]
        try:
            from transformers import ClapModel, ClapProcessor

            model = ClapModel.from_pretrained(CLAP_REPO).to(device).eval()
            processor = ClapProcessor.from_pretrained(CLAP_REPO)
        except Exception as err:  # noqa: BLE001
            log.exception("CLAP load failed")
            raise friendly_download_error(err, CLAP_REPO) from err
        _cache[cache_key] = (model, processor)
        return _cache[cache_key]

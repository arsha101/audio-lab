"""The laptop engine: the backup when Colab is not available."""

from __future__ import annotations

import threading

from audiolab.core.gpu import GpuInfo, pick_sfx_model
from audiolab.core.sfx import SfxGenerator

_lock = threading.Lock()
_generator: SfxGenerator | None = None


def get_local_generator(gpu: GpuInfo) -> SfxGenerator:
    """One shared laptop generator; its model loads on the first job."""
    global _generator
    with _lock:
        if _generator is None:
            device = "cuda" if gpu.torch_cuda else "cpu"
            _generator = SfxGenerator(pick_sfx_model(gpu.vram_gb), device, engine="laptop")
        return _generator


def local_badge(gpu: GpuInfo) -> str:
    if not gpu.name:
        return "🖥️ Laptop · CPU only (no NVIDIA GPU found)"
    text = f"🖥️ Laptop · {gpu.short_name} ({gpu.vram_gb:.0f} GB)"
    if not gpu.torch_cuda:
        text += " · GPU PyTorch not installed yet"
    return text

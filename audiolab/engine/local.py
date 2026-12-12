"""The laptop engine (Phase 0: status only)."""

from __future__ import annotations

from audiolab.core.gpu import GpuInfo


def local_badge(gpu: GpuInfo) -> str:
    if not gpu.name:
        return "🖥️ Laptop · CPU only (no NVIDIA GPU found)"
    text = f"🖥️ Laptop · {gpu.short_name} ({gpu.vram_gb:.0f} GB)"
    if not gpu.torch_cuda:
        text += " · GPU PyTorch not installed yet"
    return text

"""Find the GPU and pick a model size that fits its memory."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass

# Stable Audio Open 1.0 needs roughly 3.5 GB in fp16 plus headroom for the
# desktop; below this we use the smaller model so generation stays fast.
FULL_MODEL_MIN_VRAM_GB = 8.0


@dataclass(frozen=True)
class GpuInfo:
    name: str | None
    vram_gb: float
    torch_cuda: bool  # True only when PyTorch can actually use the GPU

    @property
    def short_name(self) -> str:
        if not self.name:
            return "CPU"
        return self.name.replace("NVIDIA ", "").replace("GeForce ", "")


def parse_nvidia_smi(text: str) -> list[tuple[str, float]]:
    """Parse ``nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits``."""
    gpus = []
    for line in text.strip().splitlines():
        name, _, mib = line.rpartition(",")
        try:
            gpus.append((name.strip(), float(mib) / 1024))
        except ValueError:
            continue
    return gpus


def _from_torch() -> GpuInfo | None:
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        props = torch.cuda.get_device_properties(0)
    except Exception:  # not installed, half-installed, or a broken CUDA setup
        return None
    return GpuInfo(props.name, props.total_memory / 1024**3, True)


def _from_nvidia_smi() -> GpuInfo | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run(
            [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    gpus = parse_nvidia_smi(out)
    return GpuInfo(gpus[0][0], gpus[0][1], False) if gpus else None


def detect_gpu() -> GpuInfo:
    return _from_torch() or _from_nvidia_smi() or GpuInfo(None, 0.0, False)


def pick_sfx_model(vram_gb: float) -> str:
    """Model key for the laptop: the full model only on GPUs with room for it."""
    return (
        "stable-audio-open-1.0" if vram_gb >= FULL_MODEL_MIN_VRAM_GB else "stable-audio-open-small"
    )

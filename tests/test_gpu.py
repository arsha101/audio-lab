from audiolab.core.gpu import GpuInfo, parse_nvidia_smi, pick_sfx_model
from audiolab.engine.local import local_badge


def test_parse_nvidia_smi():
    assert parse_nvidia_smi("NVIDIA GeForce RTX 3050 Laptop GPU, 4096\n") == [
        ("NVIDIA GeForce RTX 3050 Laptop GPU", 4.0)
    ]
    assert parse_nvidia_smi("garbage\n") == []


def test_model_choice_by_vram():
    assert pick_sfx_model(4.0) == "stable-audio-open-small"
    assert pick_sfx_model(0.0) == "stable-audio-open-small"
    assert pick_sfx_model(15.0) == "stable-audio-open-1.0"


def test_badges():
    gpu = GpuInfo("NVIDIA GeForce RTX 3050 Laptop GPU", 4.0, False)
    assert (
        local_badge(gpu) == "🖥️ Laptop · RTX 3050 Laptop GPU (4 GB) · GPU PyTorch not installed yet"
    )
    assert "not installed" not in local_badge(GpuInfo(gpu.name, 4.0, True))
    assert "CPU only" in local_badge(GpuInfo(None, 0.0, False))

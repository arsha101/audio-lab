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


def test_low_vram_warning():
    from audiolab.core.gpu import low_vram_warning

    assert low_vram_warning(None, False) is None
    assert low_vram_warning(2.0, False) is None
    assert "1.2 GB" in low_vram_warning(1.2, False)
    assert low_vram_warning(1.2, True) is None
    assert low_vram_warning(0.3, True) is not None


def test_busy_gpu_warning():
    from audiolab.core.gpu import busy_gpu_warning

    assert busy_gpu_warning(None) is None
    assert busy_gpu_warning(10) is None
    assert "95% busy" in busy_gpu_warning(95)

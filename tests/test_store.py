import numpy as np
import soundfile as sf

from audiolab.library.store import guess_category, read_sidecar, save_sound, slugify


def test_slugify():
    assert slugify("Fast WHOOSH, swish!! (transition)") == "fast-whoosh-swish-transition"
    assert slugify("???") == "sound"
    assert len(slugify("a" * 100)) == 40


def test_guess_category():
    assert guess_category("fast cinematic whoosh") == "whoosh"
    assert guess_category("deep bass impact hit") == "impact"
    assert guess_category("gentle rain on a window") == "nature"
    assert guess_category("something odd") == "other"


def test_save_sound_writes_premiere_wav_and_sidecar(tmp_path):
    audio = np.zeros((48_000, 2), np.float32)
    audio[100, 0] = 0.5
    path = save_sound(
        audio, tmp_path / "sfx" / "whoosh", "Fast whoosh", {"prompt": "fast whoosh", "seed": 7}
    )
    info = sf.info(path)
    assert (info.samplerate, info.channels, info.subtype) == (48_000, 2, "PCM_24")
    assert path.name.startswith("fast-whoosh_")
    meta = read_sidecar(path)
    assert meta["prompt"] == "fast whoosh" and meta["seed"] == 7 and meta["duration"] == 1.0

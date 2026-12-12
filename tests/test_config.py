from pathlib import Path

from audiolab.config import LIBRARY_FOLDER, ensure_library, get_settings, suggest_drive_path


def test_local_library_when_drive_not_set(tmp_path):
    s = get_settings(env={}, candidates=[])
    assert not s.using_drive
    assert s.library_root.name == "local_library"
    assert s.suggested_drive is None
    assert not s.hf_token_set


def test_drive_used_only_when_configured(tmp_path):
    s = get_settings(env={"AUDIOLAB_DRIVE_PATH": str(tmp_path), "HF_TOKEN": "x"}, candidates=[])
    assert s.using_drive
    assert s.library_root == tmp_path / LIBRARY_FOLDER
    assert s.sfx_dir == tmp_path / LIBRARY_FOLDER / "library" / "sfx"
    assert s.hf_token_set


def test_detected_drive_is_only_a_suggestion(tmp_path):
    s = get_settings(env={}, candidates=[Path(tmp_path / "missing"), tmp_path])
    assert s.suggested_drive == tmp_path
    assert not s.using_drive


def test_suggest_drive_none_when_absent(tmp_path):
    assert suggest_drive_path([tmp_path / "nope"]) is None


def test_ensure_library_creates_folders(tmp_path):
    s = get_settings(env={"AUDIOLAB_DRIVE_PATH": str(tmp_path)}, candidates=[])
    ensure_library(s)
    assert s.sfx_dir.is_dir() and s.stems_dir.is_dir() and s.separated_dir.is_dir()

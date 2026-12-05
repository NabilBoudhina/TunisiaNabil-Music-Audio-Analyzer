import pytest
from backend.source_separation import (
    ALLOWED_MODELS, demucs_available, safe_track_name, validate_model, separate_audio
)

def test_allowed_models_are_fixed_and_valid():
    assert validate_model("htdemucs") == "htdemucs"
    assert validate_model("htdemucs_ft") == "htdemucs_ft"
    assert validate_model("htdemucs_6s") == "htdemucs_6s"
    with pytest.raises(ValueError):
        validate_model("__import__('os').system('echo unsafe')")

def test_safe_track_name_removes_path_and_shell_characters():
    assert safe_track_name("../../A strange track!.wav") == "A_strange_track"
    assert safe_track_name("...") == "audio"

def test_missing_demucs_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setattr("backend.source_separation.demucs_available", lambda: False)
    source = tmp_path / "source.wav"
    source.write_bytes(b"not audio but non-empty")
    with pytest.raises(RuntimeError, match="not installed"):
        separate_audio(source, tmp_path / "out")

def test_empty_source_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.source_separation.demucs_available", lambda: True)
    source = tmp_path / "empty.wav"
    source.write_bytes(b"")
    with pytest.raises(ValueError, match="missing or empty"):
        separate_audio(source, tmp_path / "out")


def test_model_weights_cache_check_returns_false_without_demucs(monkeypatch):
    from backend import source_separation as module
    monkeypatch.setattr(module, "demucs_available", lambda: False)
    assert module.model_weights_cached("htdemucs") is False

def test_separation_refuses_uncached_weights(monkeypatch, tmp_path):
    from backend import source_separation as module
    monkeypatch.setattr(module, "demucs_available", lambda: True)
    monkeypatch.setattr(module, "model_weights_cached", lambda model: False)
    source = tmp_path / "source.wav"
    source.write_bytes(b"nonempty")
    with pytest.raises(RuntimeError, match="will not download"):
        module.separate_audio(source, tmp_path / "out")

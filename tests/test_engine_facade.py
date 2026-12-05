"""Contract tests for the stable engine facade (no audio fixture required)."""
from engine.audio_engine import capabilities, ENGINE_VERSION


def test_engine_capabilities_contract():
    info = capabilities()
    assert ENGINE_VERSION == "0.4.0"
    assert info["engine_version"] == "0.4.0"
    assert info["core_analysis"] is True
    assert info["advanced_analysis"] is True
    assert info["vocal_melody_analysis"] is True
    assert info["descriptive_comparison"] is True

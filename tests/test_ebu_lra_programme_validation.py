from pathlib import Path

import numpy as np
import soundfile as sf

from scripts import validate_ebu_lra_programmes as validator


def test_missing_authentic_programme_fixtures_are_not_pass():
    report = validator.build_report({})
    assert report["status"] == "INCOMPLETE_OR_FAILED"
    assert report["summary"]["NOT_RUN"] == 2
    assert report["summary"]["PASS"] == 0


def test_missing_fixture_path_is_not_run():
    result = validator.validate_case(5, "/definitely/not/an/ebu-nlr.wav")
    assert result["status"] == "NOT_RUN"
    assert "does not exist" in result["reason"]


def test_authentic_programme_runner_records_measurement_and_hash(tmp_path, monkeypatch):
    fixture = tmp_path / "programme.wav"
    audio = np.zeros((4800, 2), dtype=np.float64)
    sf.write(fixture, audio, 48000, subtype="PCM_24")
    monkeypatch.setattr(validator, "loudness_range_ebu", lambda channels, sr: 5.25)

    result = validator.validate_case(5, str(fixture))

    assert result["status"] == "PASS"
    assert result["programme_type"] == "NLR"
    assert result["sample_rate_hz"] == 48000
    assert result["channels"] == 2
    assert len(result["sha256"]) == 64
    assert result["measured_lra_lu"] == 5.25


def test_programme_runner_rejects_mono_fixture(tmp_path):
    fixture = tmp_path / "mono.wav"
    sf.write(fixture, np.zeros(4800), 48000)
    result = validator.validate_case(6, str(fixture))
    assert result["status"] == "ERROR"
    assert "stereo" in result["reason"]


def test_programme_runner_rejects_wrong_sample_rate(tmp_path):
    fixture = tmp_path / "wrong-rate.wav"
    sf.write(fixture, np.zeros((4800, 2)), 44100)
    result = validator.validate_case(5, str(fixture))
    assert result["status"] == "ERROR"
    assert "48000 Hz" in result["reason"]

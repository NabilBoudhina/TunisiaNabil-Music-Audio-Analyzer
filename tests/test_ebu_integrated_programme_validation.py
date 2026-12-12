import numpy as np
import soundfile as sf

from scripts import validate_ebu_integrated_programmes as validator


def test_missing_authentic_programme_fixtures_are_not_pass():
    report = validator.build_report({})
    assert report["status"] == "INCOMPLETE_OR_FAILED"
    assert report["summary"]["NOT_RUN"] == 2
    assert report["summary"]["PASS"] == 0


def test_missing_fixture_path_is_not_run():
    result = validator.validate_case(7, "/definitely/not/an/ebu-nlr.wav")
    assert result["status"] == "NOT_RUN"
    assert "does not exist" in result["reason"]


def test_authentic_programme_runner_records_integrated_measurement_and_hash(tmp_path, monkeypatch):
    fixture = tmp_path / "programme.wav"
    sf.write(fixture, np.zeros((48000, 2)), 48000, subtype="PCM_24")

    class FakeMeter:
        def __init__(self, sample_rate):
            assert sample_rate == 48000

        def integrated_loudness(self, audio):
            assert audio.shape == (48000, 2)
            return -22.95

    monkeypatch.setattr(validator.pyln, "Meter", FakeMeter)
    result = validator.validate_case(7, str(fixture))

    assert result["status"] == "PASS"
    assert result["programme_type"] == "NLR"
    assert result["sample_rate_hz"] == 48000
    assert result["channels"] == 2
    assert len(result["sha256"]) == 64
    assert result["measured_integrated_lufs"] == -22.95
    assert result["measured_loudness_offset_lu"] == 0.05


def test_programme_runner_rejects_mono_fixture(tmp_path):
    fixture = tmp_path / "mono.wav"
    sf.write(fixture, np.zeros(48000), 48000)
    result = validator.validate_case(8, str(fixture))
    assert result["status"] == "ERROR"
    assert "stereo" in result["reason"]


def test_programme_runner_rejects_wrong_sample_rate(tmp_path):
    fixture = tmp_path / "wrong-rate.wav"
    sf.write(fixture, np.zeros((48000, 2)), 44100)
    result = validator.validate_case(7, str(fixture))
    assert result["status"] == "ERROR"
    assert "48000 Hz" in result["reason"]


def test_programme_runner_enforces_point_one_lu_tolerance(tmp_path, monkeypatch):
    fixture = tmp_path / "programme.wav"
    sf.write(fixture, np.zeros((48000, 2)), 48000, subtype="PCM_24")

    class FakeMeter:
        def __init__(self, sample_rate):
            pass

        def integrated_loudness(self, audio):
            return -22.89

    monkeypatch.setattr(validator.pyln, "Meter", FakeMeter)
    result = validator.validate_case(8, str(fixture))
    assert result["status"] == "FAIL"
    assert result["difference_lu"] == 0.11

from scripts.validate_ebu_true_peak import build_report, validate_case


def test_missing_official_fixtures_are_not_reported_as_pass():
    report = build_report({})
    assert report["status"] == "INCOMPLETE_OR_FAILED"
    assert report["summary"]["NOT_RUN"] == 4
    assert report["summary"]["PASS"] == 0


def test_missing_path_is_not_run():
    result = validate_case(20, "/definitely/not/a/real/ebu-case-20.wav")
    assert result["status"] == "NOT_RUN"
    assert "does not exist" in result["reason"]


def test_true_peak_fixture_runner_rejects_wrong_sample_rate(tmp_path):
    import numpy as np
    import soundfile as sf

    fixture = tmp_path / "wrong-rate.wav"
    sf.write(fixture, np.zeros((4800, 2)), 44100)
    result = validate_case(20, str(fixture))
    assert result["status"] == "ERROR"
    assert "48000 Hz" in result["reason"]


def test_true_peak_fixture_runner_rejects_mono_audio(tmp_path):
    import numpy as np
    import soundfile as sf

    fixture = tmp_path / "mono.wav"
    sf.write(fixture, np.zeros(4800), 48000)
    result = validate_case(20, str(fixture))
    assert result["status"] == "ERROR"
    assert "stereo" in result["reason"]


def test_true_peak_runner_rejects_reusing_one_file_for_multiple_offsets(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    from scripts import validate_ebu_true_peak as validator

    fixture = tmp_path / "same.wav"
    sf.write(fixture, np.full((4800, 2), 0.5), 48000)
    monkeypatch.setattr(validator, "true_peak_dbtp", lambda channels: 0.0)

    report = validator.build_report({n: str(fixture) for n in range(20, 24)})

    assert report["status"] == "INCOMPLETE_OR_FAILED"
    assert report["summary"]["PASS"] == 1
    assert report["summary"]["ERROR"] == 3
    assert "duplicates case 20" in report["cases"][1]["reason"]


def test_true_peak_fixture_runner_rejects_unsupported_case_number():
    import pytest

    with pytest.raises(ValueError, match="Unsupported EBU Tech 3341 true-peak case"):
        validate_case(24, None)

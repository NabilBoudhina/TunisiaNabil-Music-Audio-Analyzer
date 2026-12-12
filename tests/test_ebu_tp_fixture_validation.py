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

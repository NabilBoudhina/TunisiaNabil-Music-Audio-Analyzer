import numpy as np
import soundfile as sf
import pytest
from backend.timbre_dataset import extract_timbre_segment_features


def test_extract_timbre_segment_features_returns_expected_descriptor_groups(tmp_path):
    sr = 22050
    t = np.arange(sr * 3) / sr
    y = (0.35 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    path = tmp_path / 'tone.wav'
    sf.write(path, y, sr)
    result = extract_timbre_segment_features(str(path), 0.5, 2.5)
    assert result['segment_duration_s'] == pytest.approx(2.0, abs=0.02)
    assert 'spectral_centroid_hz' in result
    assert len(result['mfcc_13']) == 13
    assert len(result['spectral_contrast_bands']) >= 5
    assert 0 <= result['hpss_harmonic_energy_ratio'] <= 1
    assert 0 <= result['hpss_percussive_energy_ratio'] <= 1


def test_extract_timbre_segment_rejects_too_short_segment(tmp_path):
    with pytest.raises(ValueError, match='0.5 seconds'):
        extract_timbre_segment_features(str(tmp_path / 'missing.wav'), 0, 0.2)


def test_extract_timbre_segment_rejects_invalid_times(tmp_path):
    with pytest.raises(ValueError, match='invalid'):
        extract_timbre_segment_features(str(tmp_path / 'missing.wav'), 2, 1)

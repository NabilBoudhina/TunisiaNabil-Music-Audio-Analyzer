import numpy as np
import pytest

from backend.analyzer import true_peak_dbtp


def test_true_peak_detects_intersample_peak_above_sample_peak():
    # A quarter-cycle sinusoid with an intentionally offset sample phase.
    n = np.arange(4096, dtype=np.float64)
    signal = 0.8 * np.sin(2 * np.pi * 0.25 * n + 0.37)
    sample_peak_dbfs = 20 * np.log10(np.max(np.abs(signal)))
    true_peak_dbtp_value = true_peak_dbtp(signal[np.newaxis, :])
    assert true_peak_dbtp_value > sample_peak_dbfs + 0.5


def test_true_peak_is_not_below_sample_peak_for_sine():
    n = np.arange(4096, dtype=np.float64)
    signal = 0.5 * np.sin(2 * np.pi * 0.1 * n + 0.2)
    sample_peak_dbfs = 20 * np.log10(np.max(np.abs(signal)))
    assert true_peak_dbtp(signal[np.newaxis, :]) >= sample_peak_dbfs - 0.02


def test_true_peak_handles_stereo_channels_independently():
    n = np.arange(2048, dtype=np.float64)
    left = 0.2 * np.sin(2 * np.pi * 0.1 * n)
    right = 0.7 * np.sin(2 * np.pi * 0.25 * n + 0.37)
    measured = true_peak_dbtp(np.vstack([left, right]))
    assert measured > 20 * np.log10(np.max(np.abs(left))) + 5


def test_true_peak_rejects_invalid_input():
    with pytest.raises(ValueError):
        true_peak_dbtp(np.zeros((1, 0)))
    with pytest.raises(ValueError):
        true_peak_dbtp(np.array([[0.0, np.nan, 0.0]]))
    with pytest.raises(ValueError):
        true_peak_dbtp(np.zeros((1, 10)), oversample=2)

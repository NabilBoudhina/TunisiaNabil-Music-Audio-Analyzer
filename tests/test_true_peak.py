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

@pytest.mark.parametrize(
    "frequency_fraction, amplitude, phase_degrees, expected_dbtp",
    [
        (1 / 4, 0.50, 0.0, -6.0),    # EBU Tech 3341 test 15
        (1 / 4, 0.50, 45.0, -6.0),   # test 16
        (1 / 6, 0.50, 60.0, -6.0),   # test 17
        (1 / 8, 0.50, 67.5, -6.0),   # test 18
        (1 / 4, 1.41, 45.0, 3.0),    # test 19
    ],
)
def test_ebu_tech3341_true_peak_minimum_signals_15_to_19(
    frequency_fraction, amplitude, phase_degrees, expected_dbtp
):
    """Check EBU Tech 3341:2023 true-peak test signals 15–19.

    The published acceptance interval is +0.2/-0.4 dB around the
    expected maximum true-peak level. Signals are generated at 48 kHz
    and tapered with 10 ms cosine fades as specified by the document.
    """
    sr = 48000
    duration = 0.25
    n = np.arange(int(sr * duration), dtype=np.float64)
    phase = np.deg2rad(phase_degrees)
    signal = amplitude * np.sin(
        2.0 * np.pi * (sr * frequency_fraction) * n / sr + phase
    )
    fade_samples = int(round(0.010 * sr))
    fade = np.ones_like(signal)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade_samples))
    fade[:fade_samples] = ramp
    fade[-fade_samples:] = ramp[::-1]
    signal *= fade
    stereo = np.vstack((signal, signal))
    measured = true_peak_dbtp(stereo)
    error = measured - expected_dbtp
    assert -0.4 <= error <= 0.2, (
        f"EBU Tech 3341 expected {expected_dbtp:+.1f} dBTP "
        f"(+0.2/-0.4 dB), measured {measured:+.3f} dBTP"
    )

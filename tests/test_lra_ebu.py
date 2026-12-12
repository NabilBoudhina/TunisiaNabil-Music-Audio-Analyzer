import numpy as np

from backend import analyzer
from backend.analyzer import (
    lra_from_short_term_loudness,
    loudness_range_ebu,
    short_term_loudness_ebu,
    measure_loudness_metrics,
)


def test_lra_ebu_tech3342_reference_example():
    # Example demonstrates the absolute and relative gates:
    # -90 is removed by the absolute gate; -60 is removed by the relative gate.
    values = [-90.0] + [-60.0] * 10 + [-26.0] * 10 + [-18.0] * 10
    assert lra_from_short_term_loudness(values) == 8.0


def test_lra_returns_none_when_no_values_survive_absolute_gate():
    assert lra_from_short_term_loudness([-90.0, -80.0, np.nan]) is None


def test_lra_ignores_non_finite_values():
    values = [-26.0] * 10 + [-18.0] * 10 + [np.nan, np.inf]
    assert lra_from_short_term_loudness(values) == 8.0


def test_lra_uses_nearest_rank_style_ebu_percentile_indices():
    # 20 valid readings: nearest-index P10 selects index 2, P95 index 18.
    values = np.arange(20, dtype=float) - 30.0
    result = lra_from_short_term_loudness(values)
    assert result == 16.0


def test_short_term_loudness_uses_3s_window_and_10hz_hop():
    sr = 8000
    time = np.arange(sr * 4, dtype=float) / sr
    signal = 0.1 * np.sin(2 * np.pi * 1000 * time)
    readings = short_term_loudness_ebu(signal[np.newaxis, :], sr)
    # 4 s source + 1.5 s latency padding; 3 s window; 0.1 s hop.
    assert readings.size == 26
    assert np.all(np.isfinite(readings))


def test_short_term_loudness_rejects_unsupported_channel_layout():
    with np.testing.assert_raises(ValueError):
        short_term_loudness_ebu(np.zeros((3, 40000)), 8000)



def test_integrated_loudness_survives_lra_failure(monkeypatch):
    class FakeMeter:
        def __init__(self, sr):
            self.sr = sr

        def integrated_loudness(self, audio):
            return -14.25

    monkeypatch.setattr(analyzer.pyln, "Meter", FakeMeter)

    def fail_lra(channels, sr):
        raise RuntimeError("simulated LRA failure")

    monkeypatch.setattr(analyzer, "loudness_range_ebu", fail_lra)
    integrated, lra = measure_loudness_metrics(np.zeros((1, 8000)), 8000)

    assert integrated == -14.25
    assert lra is None


def test_lra_survives_integrated_loudness_failure(monkeypatch):
    class FakeMeter:
        def __init__(self, sr):
            pass

        def integrated_loudness(self, audio):
            raise RuntimeError("simulated integrated loudness failure")

    monkeypatch.setattr(analyzer.pyln, "Meter", FakeMeter)
    monkeypatch.setattr(analyzer, "loudness_range_ebu", lambda channels, sr: 5.5)

    integrated, lra = measure_loudness_metrics(np.zeros((1, 8000)), 8000)

    assert integrated is None
    assert lra == 5.5


def _stereo_tone_segment(sr, seconds, level_dbfs):
    time = np.arange(int(sr * seconds), dtype=np.float64) / sr
    amplitude = 10.0 ** (level_dbfs / 20.0)
    tone = amplitude * np.sin(2.0 * np.pi * 1000.0 * time)
    return np.vstack((tone, tone))


def test_ebu_tech3342_minimum_requirement_tone_signals():
    """Check the four published EBU Tech 3342 LRA tone test cases.

    Expected values and +/-1 LU tolerances are taken from Table 1
    (minimum requirements test signals), EBU Tech 3342 v4, 2023.
    """
    sr = 48000
    cases = [
        ([-20.0, -30.0], 10.0),
        ([-20.0, -15.0], 5.0),
        ([-40.0, -20.0], 20.0),
        ([-50.0, -35.0, -20.0, -35.0, -50.0], 15.0),
    ]
    for levels, expected_lra in cases:
        signal = np.concatenate(
            [_stereo_tone_segment(sr, 20.0, level) for level in levels],
            axis=1,
        )
        measured_lra = loudness_range_ebu(signal, sr)
        assert measured_lra is not None
        assert abs(measured_lra - expected_lra) <= 1.0, (
            f"EBU test levels {levels}: expected {expected_lra} +/- 1 LU, "
            f"measured {measured_lra:.3f} LU"
        )


def test_k_weighting_uses_public_filter_api_and_reference_coefficients():
    filters = analyzer._k_weighting_filters(48000)
    assert len(filters) == 2
    expected = [
        (
            [1.5351828863637502, -2.691804030199196, 1.198426263333146],
            [1.0, -1.6906995865986896, 0.7325047060963897],
        ),
        (
            [0.9950442970178917, -1.9900885940357833, 0.9950442970178917],
            [1.0, -1.990076284018423, 0.9901009040531438],
        ),
    ]
    for filter_stage, (expected_b, expected_a) in zip(filters, expected):
        np.testing.assert_allclose(filter_stage.b, expected_b, rtol=0, atol=1e-12)
        np.testing.assert_allclose(filter_stage.a, expected_a, rtol=0, atol=1e-12)


def test_short_term_loudness_does_not_access_meter_private_filters(monkeypatch):
    class MeterWithoutPrivateFilters:
        def __init__(self, sr):
            raise AssertionError("Short-term LRA must not instantiate Meter")

    monkeypatch.setattr(analyzer.pyln, "Meter", MeterWithoutPrivateFilters)
    sr = 8000
    time = np.arange(sr * 3, dtype=np.float64) / sr
    tone = 0.1 * np.sin(2 * np.pi * 1000 * time)
    values = analyzer.short_term_loudness_ebu(tone[np.newaxis, :], sr)
    assert values.size > 0
    assert np.all(np.isfinite(values))

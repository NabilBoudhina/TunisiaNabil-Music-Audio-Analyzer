import numpy as np

from backend import analyzer
from backend.analyzer import (
    lra_from_short_term_loudness,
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

import pytest
from backend.melody_research import (
    intervals_from_note_events, detect_jins_candidates,
    compare_melodic_contours,
)


def events(pitches, offset=0):
    return [
        {'start_s': i * 0.5, 'end_s': i * 0.5 + 0.4,
         'midi': int(p + offset), 'note': f'N{i}'}
        for i, p in enumerate(pitches)
    ]


def test_interval_analysis_reports_signed_intervals_and_directions():
    result = intervals_from_note_events(events([60, 62, 64, 63]))
    assert result['intervals_semitones'] == [2.0, 2.0, -1.0]
    assert result['directions'] == ['ascending', 'ascending', 'descending']
    assert len(result['intervals_quartertones']) == 3


def test_interval_analysis_requires_two_events():
    with pytest.raises(ValueError):
        intervals_from_note_events(events([60]))


def test_jins_detector_returns_windows_and_explicit_caveats():
    result = detect_jins_candidates(events([60, 62, 64, 65, 67, 69]))
    assert len(result['windows']) == 3
    assert result['windows'][0]['top_candidates']
    assert any('not confirmed' in x for x in result['limitations'])


def test_jins_detector_requires_four_events():
    with pytest.raises(ValueError):
        detect_jins_candidates(events([60, 62, 64]))


def test_melody_similarity_is_transposition_invariant_for_same_interval_shape():
    result = compare_melodic_contours(events([60, 62, 64, 63, 67]), events([65, 67, 69, 68, 72]))
    assert result['interval_shape_similarity'] == pytest.approx(1.0)
    assert result['normalized_interval_dtw_cost'] == pytest.approx(0.0)
    assert 'does not establish copying' in result['interpretation']


def test_melody_similarity_rejects_short_contours():
    with pytest.raises(ValueError):
        compare_melodic_contours(events([60, 62]), events([65, 67, 69]))

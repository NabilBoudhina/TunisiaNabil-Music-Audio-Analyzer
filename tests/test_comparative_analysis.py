import pytest

from backend.comparative_analysis import build_relative_comparison


def sample_tracks():
    return [
        {'id': 'a', 'title': 'Track A', 'metrics': {'integrated_lufs': -8.2, 'lra': 4.0}},
        {'id': 'b', 'title': 'Track B', 'metrics': {'integrated_lufs': -11.4, 'lra': 6.5}},
        {'id': 'c', 'title': 'Track C', 'metrics': {'integrated_lufs': None, 'lra': 5.0}},
    ]


def test_comparison_reports_values_and_deltas_without_ranking():
    result = build_relative_comparison(
        sample_tracks(), {'integrated_lufs': 'LUFS', 'lra': 'LU'}, reference_id='b'
    )
    loudness = result['metrics'][0]
    assert [item['track_id'] for item in loudness['values']] == ['a', 'b', 'c']
    assert loudness['values'][0]['delta_from_reference'] == pytest.approx(3.2)
    assert loudness['values'][1]['delta_from_reference'] == 0.0
    assert loudness['values'][2]['status'] == 'not_measured'
    assert loudness['values'][2]['delta_from_reference'] is None
    assert result['ranking'] is None
    assert result['overall_quality_score'] is None
    assert result['comparison_type'] == 'relative_descriptive'


def test_comparison_without_reference_does_not_invent_deltas():
    result = build_relative_comparison(sample_tracks(), {'lra': 'LU'})
    assert result['reference_track_id'] is None
    assert all(v['delta_from_reference'] is None for v in result['metrics'][0]['values'])


def test_missing_non_finite_and_boolean_values_are_not_measured():
    tracks = [
        {'id': 'a', 'title': 'A', 'metrics': {'m': float('nan')}},
        {'id': 'b', 'title': 'B', 'metrics': {'m': float('inf')}},
        {'id': 'c', 'title': 'C', 'metrics': {'m': True}},
    ]
    result = build_relative_comparison(tracks, {'m': 'dB'}, reference_id='a')
    assert all(v['value'] is None for v in result['metrics'][0]['values'])
    assert all(v['status'] == 'not_measured' for v in result['metrics'][0]['values'])


def test_reference_must_exist():
    with pytest.raises(ValueError, match='reference_id'):
        build_relative_comparison(sample_tracks(), {'lra': 'LU'}, reference_id='unknown')


def test_duplicate_track_ids_are_rejected():
    tracks = sample_tracks()[:2] + [sample_tracks()[0]]
    with pytest.raises(ValueError, match='Duplicate'):
        build_relative_comparison(tracks, {'lra': 'LU'})


def test_empty_track_list_is_rejected():
    with pytest.raises(ValueError, match='At least one'):
        build_relative_comparison([], {'lra': 'LU'})


def test_invalid_track_metadata_is_rejected():
    with pytest.raises(ValueError, match='title'):
        build_relative_comparison([{'id': 'a', 'title': ' ', 'metrics': {}}], {'lra': 'LU'})


def test_notice_separates_technical_reference_from_aesthetics():
    result = build_relative_comparison(sample_tracks(), {'lra': 'LU'})
    assert 'not an aesthetic standard' in result['notice']

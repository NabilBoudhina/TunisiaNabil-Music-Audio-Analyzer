import pytest
import numpy as np
from backend.intelligent_music import rank_chords, analyze_ornamentation_events


def test_rank_chords_finds_c_major_template_candidate():
    chroma = np.zeros(12)
    chroma[[0, 4, 7]] = 1
    result = rank_chords(chroma, 3)
    assert result[0]['root'] == 'C'
    assert result[0]['quality'] == 'major'
    assert result[0]['template_similarity'] == pytest.approx(1.0)


def test_rank_chords_rejects_invalid_profile():
    with pytest.raises(ValueError):
        rank_chords(np.zeros(12))


def test_ornamentation_screen_flags_short_note_and_trill_candidate():
    events = [
        {'start_s': 0.00, 'end_s': 0.30, 'midi': 60},
        {'start_s': 0.31, 'end_s': 0.34, 'midi': 62},
        {'start_s': 0.39, 'end_s': 0.53, 'midi': 60},
        {'start_s': 0.54, 'end_s': 0.68, 'midi': 62},
        {'start_s': 0.70, 'end_s': 1.10, 'midi': 64},
    ]
    result = analyze_ornamentation_events(events)
    kinds = {x['type'] for x in result['candidates']}
    assert 'short_grace_note_candidate' in kinds
    assert 'rapid_alternation_trill_candidate' in kinds
    assert result['note_event_count'] == 5


def test_ornamentation_requires_enough_events():
    with pytest.raises(ValueError):
        analyze_ornamentation_events([{'start_s': 0, 'end_s': .2, 'midi': 60}] * 3)


def test_rhythm_pattern_rejects_invalid_grid_options(tmp_path):
    from backend.intelligent_music import analyze_rhythm_pattern
    with pytest.raises(ValueError):
        analyze_rhythm_pattern(str(tmp_path / 'missing.wav'), beats_per_bar=9)


def test_rhythm_pattern_reference_length_validation(tmp_path):
    from backend.intelligent_music import analyze_rhythm_pattern
    # Grid validation occurs before attempting to load the audio file.
    with pytest.raises(ValueError, match='reference_pattern'):
        analyze_rhythm_pattern(str(tmp_path / 'missing.wav'), beats_per_bar=4,
                               subdivisions=4, reference_pattern=[1, 0, 1])

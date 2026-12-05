import numpy as np
import pytest
from backend.musicology import MAQAM_TEMPLATES, score_maqam_profiles


def test_profile_ranks_matching_rast_template_high():
    profile=np.zeros(24, dtype=float)
    for degree in MAQAM_TEMPLATES['Rast']:
        profile[degree] = 1.0
    result=score_maqam_profiles(profile)
    assert result['top_candidates'][0]['maqam']=='Rast'
    assert result['top_candidates'][0]['tonic_quartertone_index']==0
    assert 0 <= result['top_candidates'][0]['template_similarity'] <= 1


def test_profile_rejects_wrong_shape():
    with pytest.raises(ValueError):
        score_maqam_profiles([1,2,3])


def test_profile_rejects_silence():
    with pytest.raises(ValueError):
        score_maqam_profiles(np.zeros(24))


def test_all_eight_templates_are_present():
    assert {'Rast','Bayati','Hijaz','Saba','Nahawand','Kurd','Ajam','Sikah'} <= set(MAQAM_TEMPLATES)


def test_phrase_timeline_reports_windowed_candidates(monkeypatch, tmp_path):
    import backend.vocal_melody as vocal_module
    from backend.musicology import analyze_melodic_modal_timeline

    contour = []
    for i in range(160):
        # C-major-like semitone pitch sequence, represented by MIDI values.
        midi = [60, 64, 67, 72][i % 4]
        contour.append({'time_s': round(i * 0.1, 2), 'midi': float(midi),
                        'f0_hz': 261.63, 'voiced_probability': 0.95})
    monkeypatch.setattr(vocal_module, 'analyze_vocal_stem', lambda path: {
        'duration_s': 16.0, 'contour': contour, 'note_events': [], 'voiced_frame_percent': 100.0
    })
    fake_path = tmp_path / 'stem.wav'
    fake_path.write_bytes(b'')
    result = analyze_melodic_modal_timeline(str(fake_path), window_s=8, hop_s=4)
    assert result['file_name'] == 'stem.wav'
    assert len(result['modal_profile_windows']) >= 2
    assert len(result['modal_profile_windows'][0]['profile']) == 24
    assert 'not proof' in result['limitations'][1]


def test_phrase_timeline_rejects_invalid_window_settings():
    from backend.musicology import analyze_melodic_modal_timeline
    with pytest.raises(ValueError):
        analyze_melodic_modal_timeline('unused.wav', window_s=2, hop_s=1)

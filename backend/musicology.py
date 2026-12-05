"""Exploratory maqam/mode profile analysis for TNMAA v0.5.0.

This module compares quarter-tone pitch-class energy against transparent,
hand-authored scale-degree templates. It is NOT a trained maqam recognizer,
melody transcription system, or substitute for expert listening/transcription.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import librosa

PITCH_LABELS_24 = [
    'C', 'C+1/4', 'C#', 'C#+1/4', 'D', 'D+1/4', 'D#', 'D#+1/4',
    'E', 'E+1/4', 'F', 'F+1/4', 'F#', 'F#+1/4', 'G', 'G+1/4',
    'G#', 'G#+1/4', 'A', 'A+1/4', 'A#', 'A#+1/4', 'B', 'B+1/4'
]

# Scale degrees are encoded in 24 equal divisions of the octave (quarter-tone steps).
# Templates are simplified analytical approximations; regional/performance variants exist.
MAQAM_TEMPLATES = {
    'Rast':       [0, 4, 8, 11, 15, 19, 23],
    'Bayati':     [0, 3, 7, 10, 14, 17, 21],
    'Hijaz':      [0, 2, 8, 10, 14, 16, 22],
    'Saba':       [0, 3, 6, 10, 12, 16, 22],
    'Nahawand':   [0, 4, 7, 10, 14, 16, 22],
    'Kurd':       [0, 2, 6, 10, 14, 16, 22],
    'Ajam':       [0, 4, 8, 10, 14, 18, 22],
    'Sikah':      [0, 3, 7, 9, 13, 17, 21],
}


def _template_vector(degrees: list[int], tonic: int, spread: float = 0.72) -> np.ndarray:
    """Circular Gaussian template over 24 quarter-tone pitch classes."""
    centers = (np.asarray(degrees, dtype=int) + int(tonic)) % 24
    bins = np.arange(24)
    distances = np.minimum((bins[:, None] - centers[None, :]) % 24,
                           (centers[None, :] - bins[:, None]) % 24)
    vec = np.exp(-0.5 * (distances / spread) ** 2).sum(axis=1)
    return vec / (np.linalg.norm(vec) + 1e-12)


def score_maqam_profiles(profile: list[float] | np.ndarray, top_n: int = 8) -> dict:
    """Rank maqam/tonic template correlations for a normalized 24-bin profile."""
    observed = np.asarray(profile, dtype=float).reshape(-1)
    if observed.size != 24 or not np.all(np.isfinite(observed)):
        raise ValueError('Expected 24 finite quarter-tone pitch-class values.')
    if np.any(observed < 0) or float(observed.sum()) <= 0:
        raise ValueError('Pitch-class profile must contain non-negative, non-zero energy.')
    observed = observed / (np.linalg.norm(observed) + 1e-12)
    ranked = []
    for maqam, degrees in MAQAM_TEMPLATES.items():
        for tonic in range(24):
            template = _template_vector(degrees, tonic)
            score = float(np.dot(observed, template))
            ranked.append({'maqam': maqam, 'tonic_quartertone_index': tonic,
                           'tonic_label': PITCH_LABELS_24[tonic],
                           'template_similarity': round(score, 5)})
    ranked.sort(key=lambda x: x['template_similarity'], reverse=True)
    # Aggregate by maqam name to show whether the profile supports a family consistently.
    family_best = {}
    for item in ranked:
        family_best.setdefault(item['maqam'], item)
    return {
        'top_candidates': ranked[:max(1, min(int(top_n), 20))],
        'best_candidate_per_maqam': sorted(family_best.values(), key=lambda x: x['template_similarity'], reverse=True),
        'score_definition': 'Cosine similarity between normalized 24-bin quarter-tone pitch-class energy and a circular Gaussian scale-degree template.',
    }


def analyze_maqam_profile(path: str, sample_rate: int = 22050) -> dict:
    """Extract a coarse 24-division pitch-class profile and rank scale templates."""
    y, sr = librosa.load(path, sr=sample_rate, mono=True, dtype=np.float32)
    if len(y) < sr * 5:
        raise ValueError('Maqam profile analysis requires at least 5 seconds of audio.')
    # Harmonic component reduces (but does not eliminate) percussive interference.
    harmonic, _ = librosa.effects.hpss(y)
    hop = 512
    cqt = np.abs(librosa.cqt(
        harmonic, sr=sr, hop_length=hop,
        fmin=librosa.note_to_hz('C1'), n_bins=7 * 24,
        bins_per_octave=24
    ))
    # Fold seven octaves into 24 quarter-tone pitch classes.
    folded = np.zeros((24, cqt.shape[1]), dtype=np.float64)
    for idx in range(cqt.shape[0]):
        folded[idx % 24] += cqt[idx]
    profile = np.mean(folded, axis=1)
    if float(profile.sum()) <= 1e-12:
        raise ValueError('Insufficient harmonic pitch energy for maqam profiling.')
    normalized = profile / profile.sum()
    ranked = score_maqam_profiles(normalized)
    entropy = float(-np.sum(normalized * np.log2(normalized + 1e-12)) / np.log2(24))
    top = ranked['top_candidates']
    margin = (top[0]['template_similarity'] - top[1]['template_similarity']) if len(top) > 1 else None
    return {
        'quartertone_pitch_class_profile': [round(float(v), 7) for v in normalized],
        'pitch_class_labels': PITCH_LABELS_24,
        'normalized_pitch_class_entropy': round(entropy, 5),
        **ranked,
        'top_candidate_margin': round(float(margin), 5) if margin is not None else None,
        'method': 'HPSS harmonic component + CQT with 24 bins per octave, folded into a 24-bin quarter-tone pitch-class energy profile; cosine ranking against simplified scale-degree templates.',
        'limitations': [
            'This is an exploratory scale-profile ranking, not definitive maqam identification.',
            'The templates are simplified and do not model all jins combinations, modulation paths, regional variants, ornamentation or intonation practice.',
            'A mixed/polyphonic recording can obscure the melodic line; isolated melody or vocal stem and expert transcription are preferable.',
            'A quarter-tone CQT grid is an equal-tempered approximation and does not measure expressive tuning deviations precisely.',
            'Candidate scores are template similarities, not probabilities or confidence percentages.'
        ]
    }


def analyze_melodic_modal_timeline(path: str, window_s: float = 8.0, hop_s: float = 4.0) -> dict:
    """Estimate a vocal F0 contour and windowed modal-profile candidates.

    Requires an isolated, predominantly monophonic lead/vocal stem. The windowed
    candidates are descriptive profile changes, not confirmed maqam modulation.
    """
    from .vocal_melody import analyze_vocal_stem

    if window_s < 4 or hop_s <= 0 or hop_s > window_s:
        raise ValueError('Use window_s >= 4 and 0 < hop_s <= window_s.')
    vocal = analyze_vocal_stem(path)
    contour = vocal.get('contour', [])
    duration = float(vocal.get('duration_s') or 0)
    if duration < 4 or not contour:
        raise ValueError('Insufficient vocal contour for phrase-level modal profiling.')

    # The existing pYIN contour is sampled at approximately 100 ms. Use its
    # voiced-probability as a weight, retaining the estimated quarter-tone bin.
    windows = []
    start = 0.0
    while start < duration:
        end = min(duration, start + window_s)
        if end - start < 4.0:
            break
        frames = [x for x in contour if start <= x['time_s'] < end and
                  x.get('midi') is not None and x.get('voiced_probability') is not None]
        if len(frames) >= 20:
            profile = np.zeros(24, dtype=float)
            for frame in frames:
                midi = float(frame['midi'])
                qbin = int(np.rint(midi * 2.0)) % 24
                profile[qbin] += max(0.0, min(1.0, float(frame['voiced_probability'])))
            if profile.sum() > 0:
                normalized = profile / profile.sum()
                ranked = score_maqam_profiles(normalized, top_n=3)
                best = ranked['top_candidates'][0]
                windows.append({
                    'start_s': round(start, 2), 'end_s': round(end, 2),
                    'voiced_frames': len(frames),
                    'voiced_coverage_percent': round(100.0 * len(frames) / max(1, int((end-start)/0.1)), 1),
                    'top_candidates': ranked['top_candidates'],
                    'best_candidate': best,
                    'profile': [round(float(v), 6) for v in normalized]
                })
        start += hop_s

    changes = []
    for previous, current in zip(windows, windows[1:]):
        a, b = previous['best_candidate'], current['best_candidate']
        if (a['maqam'], a['tonic_quartertone_index']) != (b['maqam'], b['tonic_quartertone_index']):
            changes.append({
                'time_s': current['start_s'],
                'from_candidate': {'maqam': a['maqam'], 'tonic_label': a['tonic_label'],
                                   'template_similarity': a['template_similarity']},
                'to_candidate': {'maqam': b['maqam'], 'tonic_label': b['tonic_label'],
                                 'template_similarity': b['template_similarity']},
                'interpretation': 'Adjacent windows have different top-ranked simplified templates; this is a candidate profile shift, not verified modulation.'
            })

    return {
        'file_name': Path(path).name,
        'duration_s': duration,
        'vocal_pitch_contour': vocal['contour'],
        'note_events': vocal['note_events'],
        'voiced_frame_percent': vocal['voiced_frame_percent'],
        'window_s': window_s, 'hop_s': hop_s,
        'modal_profile_windows': windows,
        'candidate_profile_shifts': changes,
        'method': 'pYIN estimated F0 on an isolated lead-vocal stem; 100 ms contour samples grouped into overlapping time windows; voiced-probability-weighted 24-bin quarter-tone pitch-class histograms ranked against the v0.5.0 simplified templates.',
        'limitations': [
            'Requires an isolated, predominantly monophonic lead-vocal or lead-instrument stem; dense polyphonic mixes are not suitable.',
            'A change in the best-ranked window template is not proof of maqam modulation. It may result from phrase content, limited voiced notes, ornamentation, tracking errors or template limitations.',
            'The simplified templates do not model jins grammar, regional variants, expressive intonation or full modal practice.',
            'Review each passage by listening and expert transcription; use longer windows and alternative stems as sensitivity checks.'
        ]
    }

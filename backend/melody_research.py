"""Exploratory melodic interval, jins-candidate and contour comparison tools.

All pitch inputs originate from the existing isolated-stem pYIN estimator.
Jins templates are simplified interval sequences and must not be treated as
formal maqam recognition or a substitute for expert transcription.
"""
from __future__ import annotations
import numpy as np

# Approximate semitone interval sequences for common lower/upper jins shapes.
# They are intentionally transparent and incomplete; regional variants exist.
JINS_TEMPLATES = {
    'Rast': [2, 2, 1],
    'Bayati': [1, 2, 2],
    'Hijaz': [1, 3, 1],
    'Saba': [1, 2, 1],
    'Nahawand': [2, 1, 2],
    'Kurd': [1, 2, 2],
    'Ajam': [2, 2, 1],
    'Sikah': [1, 3, 2],
}


def intervals_from_note_events(note_events: list[dict]) -> dict:
    """Return melodic interval and duration series from ordered pYIN note events."""
    events = sorted((e for e in note_events if e.get('midi') is not None), key=lambda e: e.get('start_s', 0))
    if len(events) < 2:
        raise ValueError('At least two detected note events are required.')
    midi = np.asarray([float(e['midi']) for e in events], dtype=float)
    intervals = np.diff(midi)
    durations = [max(0.0, float(e.get('end_s', 0)) - float(e.get('start_s', 0))) for e in events]
    return {
        'note_count': int(len(events)),
        'interval_count': int(len(intervals)),
        'intervals_semitones': [round(float(x), 3) for x in intervals],
        'intervals_quartertones': [round(float(x * 2), 3) for x in intervals],
        'directions': ['ascending' if x > 0 else 'descending' if x < 0 else 'repeated' for x in intervals],
        'durations_s': [round(x, 3) for x in durations],
        'method': 'Differences between consecutive integer MIDI note events detected by pYIN on an isolated monophonic stem; intervals are semitone-grid estimates.',
        'limitations': ['pYIN note events are estimated and quantized to semitone MIDI values in the current extractor; quarter-tone interval values here are doubled semitone estimates, not measured microtonal pitch.', 'Ornaments, melisma, note segmentation and octave errors can alter the interval sequence. Review against listening or a corrected transcription.']
    }


def detect_jins_candidates(note_events: list[dict], top_n: int = 5) -> dict:
    """Rank simplified 4-note/3-interval jins shapes over sliding note windows."""
    events = sorted((e for e in note_events if e.get('midi') is not None), key=lambda e: e.get('start_s', 0))
    if len(events) < 4:
        raise ValueError('At least four detected note events are required for jins-candidate analysis.')
    midi = np.asarray([float(e['midi']) for e in events], dtype=float)
    observed = np.diff(midi)
    windows = []
    for i in range(max(1, len(observed) - 2)):
        seq = observed[i:i+3]
        if len(seq) != 3:
            continue
        ranked = []
        for name, template in JINS_TEMPLATES.items():
            # Compare absolute melodic intervals; allow reversed direction by
            # reporting contour separately, not by silently changing intervals.
            error = float(np.sqrt(np.mean((np.abs(seq) - np.asarray(template, dtype=float)) ** 2)))
            score = float(np.exp(-error / 3.0))
            ranked.append({'jins_candidate': name, 'template_similarity': round(score, 5),
                           'interval_rmse_semitones': round(error, 3)})
        ranked.sort(key=lambda x: x['template_similarity'], reverse=True)
        start = float(events[i].get('start_s', 0)); end = float(events[i+3].get('end_s', events[i+3].get('start_s', 0)))
        windows.append({'start_s': round(start, 3), 'end_s': round(end, 3),
                        'observed_intervals_semitones': [round(float(x), 3) for x in seq],
                        'contour': ['ascending' if x > 0 else 'descending' if x < 0 else 'repeated' for x in seq],
                        'top_candidates': ranked[:max(1, min(int(top_n), 8))]})
    counts: dict[str, list[float]] = {}
    for w in windows:
        if w['top_candidates']:
            c = w['top_candidates'][0]
            counts.setdefault(c['jins_candidate'], []).append(c['template_similarity'])
    summary = [{'jins_candidate': k, 'window_count': len(v), 'mean_template_similarity': round(float(np.mean(v)), 5)}
               for k, v in counts.items()]
    summary.sort(key=lambda x: (x['window_count'], x['mean_template_similarity']), reverse=True)
    return {
        'windows': windows,
        'summary': summary,
        'method': 'Sliding four-note windows; absolute three-interval patterns compared with explicit simplified semitone templates using exponential RMSE similarity.',
        'limitations': ['These are jins-shape candidates only, not confirmed jins or maqam labels.', 'The current pYIN note-event stream is semitone-quantized and cannot reliably resolve Arabic quarter-tone intonation.', 'The templates omit important melodic grammar, tonic context, characteristic phrases, jins variants, modulation and performance practice.', 'Interpret scores as template similarity, not probability or confidence; expert listening and corrected transcription are required.']
    }


def _dtw_cost(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) == 0 or len(b) == 0:
        raise ValueError('Both melodies need at least one interval.')
    n, m = len(a), len(b)
    dp = np.full((n + 1, m + 1), np.inf, dtype=float)
    dp[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = abs(float(a[i-1] - b[j-1]))
            dp[i, j] = cost + min(dp[i-1, j], dp[i, j-1], dp[i-1, j-1])
    return float(dp[n, m] / max(n, m))


def compare_melodic_contours(reference_events: list[dict], comparison_events: list[dict]) -> dict:
    """Compare two note-event contours with DTW, in transposition-invariant interval space."""
    def seq(events):
        ordered = sorted((e for e in events if e.get('midi') is not None), key=lambda e: e.get('start_s', 0))
        if len(ordered) < 3:
            raise ValueError('Each melody requires at least three detected note events.')
        pitches = np.asarray([float(e['midi']) for e in ordered], dtype=float)
        return ordered, np.diff(pitches)
    ref, a = seq(reference_events); comp, b = seq(comparison_events)
    # Intervals remove absolute transposition; normalization by sequence RMS
    # reduces global interval-size differences but preserves contour direction.
    scale_a = max(float(np.sqrt(np.mean(a*a))), 1.0)
    scale_b = max(float(np.sqrt(np.mean(b*b))), 1.0)
    an, bn = a / scale_a, b / scale_b
    cost = _dtw_cost(an, bn)
    similarity = float(np.exp(-cost))
    direction_a = np.sign(a); direction_b = np.sign(b)
    direction_cost = _dtw_cost(direction_a, direction_b)
    return {
        'reference_note_count': len(ref), 'comparison_note_count': len(comp),
        'reference_interval_count': len(a), 'comparison_interval_count': len(b),
        'normalized_interval_dtw_cost': round(cost, 6),
        'interval_shape_similarity': round(similarity, 6),
        'contour_direction_dtw_cost': round(direction_cost, 6),
        'comparison_basis': 'Dynamic time warping of normalized successive MIDI interval sequences; interval representation is invariant to constant transposition.',
        'interpretation': 'A higher interval-shape similarity indicates closer estimated interval-sequence shape under this metric; it does not establish copying, influence, authorship or musical equivalence.',
        'limitations': ['Similarity depends on pYIN note segmentation and pitch estimates; errors propagate into the DTW result.', 'Rhythm and note durations are not included in this version.', 'A high score is not evidence of plagiarism or borrowing; use phrase-level score transcription, rhythmic comparison, harmonic context and expert review.', 'Only isolated, predominantly monophonic stems should be compared.']
    }

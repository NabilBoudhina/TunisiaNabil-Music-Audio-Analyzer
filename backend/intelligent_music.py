"""Exploratory music-intelligence descriptors for TNMAA v0.6.0.

Chord labels, ornament candidates and rhythm descriptors are hypotheses/features,
not authoritative transcription or regional-style classification.
"""
from pathlib import Path
import numpy as np
import librosa

PITCH_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def _unit(v):
    v = np.asarray(v, dtype=float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def _chord_templates():
    major = [0, 4, 7]
    minor = [0, 3, 7]
    templates = []
    for root in range(12):
        for quality, degrees in [('major', major), ('minor', minor)]:
            t = np.zeros(12, dtype=float)
            t[(np.asarray(degrees) + root) % 12] = 1.0
            templates.append((PITCH_NAMES[root], quality, _unit(t)))
    return templates

CHORD_TEMPLATES = _chord_templates()


def rank_chords(chroma_vector, top_n=5):
    """Rank simple major/minor triad templates against a 12-bin chroma vector."""
    x = _unit(chroma_vector)
    if x.shape != (12,) or not np.any(x):
        raise ValueError('Expected a non-zero 12-bin chroma vector.')
    scores = []
    for root, quality, template in CHORD_TEMPLATES:
        scores.append({'root': root, 'quality': quality,
                       'label': f'{root} {quality}',
                       'template_similarity': round(float(np.dot(x, template)), 5)})
    scores.sort(key=lambda z: z['template_similarity'], reverse=True)
    return scores[:max(1, min(int(top_n), 10))]


def analyze_harmony(path, sample_rate=22050, segment_seconds=2.0):
    y, sr = librosa.load(path, sr=sample_rate, mono=True, dtype=np.float32)
    if len(y) < sr * 4:
        raise ValueError('Harmony analysis requires at least 4 seconds of audio.')
    harmonic, _ = librosa.effects.hpss(y)
    hop = 512
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr, hop_length=hop)
    frames_per_segment = max(1, int(round(segment_seconds * sr / hop)))
    timeline = []
    for start in range(0, chroma.shape[1], frames_per_segment):
        stop = min(chroma.shape[1], start + frames_per_segment)
        if stop - start < max(3, int(0.35 * sr / hop)):
            continue
        profile = np.mean(chroma[:, start:stop], axis=1)
        if np.linalg.norm(profile) <= 1e-10:
            continue
        best = rank_chords(profile, 3)
        timeline.append({'start_s': round(start * hop / sr, 2),
                         'end_s': round(stop * hop / sr, 2),
                         'top_candidates': best,
                         'chroma_profile_12': [round(float(v), 5) for v in _unit(profile)]})
    global_profile = np.mean(chroma, axis=1)
    return {
        'timeline': timeline,
        'global_chord_candidates': rank_chords(global_profile, 8),
        'method': 'HPSS harmonic component; CQT chroma; fixed-duration segments; cosine ranking against 24 equal-tempered major/minor triad templates.',
        'limitations': [
            'These are triad-template candidates, not full chord transcription. Inversions, extensions, suspensions, modal harmony and non-tertian sonorities are not modeled.',
            'A segment can contain multiple chords; fixed windows may blur chord boundaries.',
            'Twelve-bin chroma does not represent quarter-tone harmony or Arabic maqam grammar.',
            'Candidate similarity scores are not probabilities. Verify labels by listening or score transcription.'
        ]
    }


def analyze_rhythm_intelligence(path, sample_rate=22050):
    y, sr = librosa.load(path, sr=sample_rate, mono=True, dtype=np.float32)
    if len(y) < sr * 4:
        raise ValueError('Rhythm analysis requires at least 4 seconds of audio.')
    _, percussive = librosa.effects.hpss(y)
    hop = 256
    onset_env = librosa.onset.onset_strength(y=percussive, sr=sr, hop_length=hop)
    onset_frames = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr,
                                               hop_length=hop, backtrack=False)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=hop)
    tempo, beat_frames = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr,
                                                 hop_length=hop, units='frames')
    beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
    ioi = np.diff(onset_times)
    ioi = ioi[(ioi >= 0.06) & (ioi <= 2.0)]
    hist, edges = np.histogram(ioi, bins=np.linspace(0.06, 2.0, 13)) if len(ioi) else (np.zeros(12), np.linspace(.06,2,13))
    phase = np.zeros(8, dtype=float)
    if len(beat_times) >= 2:
        for t in onset_times:
            j = int(np.searchsorted(beat_times, t, side='right') - 1)
            if 0 <= j < len(beat_times) - 1:
                period = beat_times[j + 1] - beat_times[j]
                if period > 0:
                    phase[min(7, int(8 * ((t - beat_times[j]) / period))) ] += 1
    if phase.sum():
        phase /= phase.sum()
    tempo_value = float(np.asarray(tempo).reshape(-1)[0]) if np.size(tempo) else 0.0
    return {
        'estimated_bpm': round(tempo_value, 2) if tempo_value > 0 else None,
        'onset_count': int(len(onset_times)),
        'onset_density_per_second': round(float(len(onset_times) / (len(y) / sr)), 4),
        'median_inter_onset_interval_s': round(float(np.median(ioi)), 4) if len(ioi) else None,
        'inter_onset_interval_cv': round(float(np.std(ioi) / (np.mean(ioi) + 1e-12)), 4) if len(ioi) > 2 else None,
        'ioi_histogram': [{'from_s': round(float(edges[i]), 3), 'to_s': round(float(edges[i+1]), 3), 'count': int(hist[i])} for i in range(len(hist))],
        'beat_phase_histogram_8': [round(float(v), 5) for v in phase],
        'method': 'HPSS percussive component; spectral-flux onset envelope; onset detection; dynamic-programming beat tracker; inter-onset interval and beat-phase summaries.',
        'limitations': [
            'Beat tracking can lock to half-time, double-time or a competing pulse.',
            'Beat-phase and onset-density descriptors are not a meter signature or a named Tunisian/Maghrebi rhythmic-cycle classifier.',
            'Percussive separation can include attacks from pitched instruments; review the onset grid by listening.'
        ]
    }


def analyze_timbre_descriptors(path, sample_rate=22050, window_seconds=2.0):
    y, sr = librosa.load(path, sr=sample_rate, mono=True, dtype=np.float32)
    if len(y) < sr * 4:
        raise ValueError('Timbre analysis requires at least 4 seconds of audio.')
    hop = 512
    win = max(1, int(round(window_seconds * sr)))
    rows = []
    for start in range(0, len(y), win):
        chunk = y[start:start+win]
        if len(chunk) < sr * 0.5:
            continue
        cent = librosa.feature.spectral_centroid(y=chunk, sr=sr, hop_length=hop)[0]
        roll = librosa.feature.spectral_rolloff(y=chunk, sr=sr, hop_length=hop)[0]
        flat = librosa.feature.spectral_flatness(y=chunk, hop_length=hop)[0]
        zcr = librosa.feature.zero_crossing_rate(chunk)[0]
        mfcc = librosa.feature.mfcc(y=chunk, sr=sr, n_mfcc=13, hop_length=hop)
        rows.append({
            'start_s': round(start / sr, 2), 'end_s': round((start + len(chunk)) / sr, 2),
            'spectral_centroid_hz_mean': round(float(np.mean(cent)), 2),
            'spectral_rolloff_85_hz_mean': round(float(np.mean(roll)), 2),
            'spectral_flatness_mean': round(float(np.mean(flat)), 5),
            'zero_crossing_rate_mean': round(float(np.mean(zcr)), 5),
            'mfcc_mean': [round(float(v), 3) for v in np.mean(mfcc, axis=1)]
        })
    return {
        'windows': rows,
        'descriptors': ['spectral_centroid_hz_mean', 'spectral_rolloff_85_hz_mean', 'spectral_flatness_mean', 'zero_crossing_rate_mean', 'mfcc_mean'],
        'method': 'Windowed spectral centroid, 85% rolloff, spectral flatness, zero-crossing rate and 13 MFCC means.',
        'limitations': [
            'These describe the mixed audio texture; they do not identify a specific instrument or instrument family.',
            'Instrument recognition requires labeled training data, source separation and validation across recording conditions.',
            'Arrangement, effects, equalization and mastering strongly influence timbre descriptors.'
        ]
    }


def analyze_ornamentation_events(note_events):
    """Heuristic ornament candidates from an already extracted monophonic note-event list."""
    if not isinstance(note_events, list) or len(note_events) < 4:
        raise ValueError('At least four note events are required for ornamentation screening.')
    events = []
    for item in note_events:
        try:
            start, end, midi = float(item['start_s']), float(item['end_s']), int(item['midi'])
        except (KeyError, TypeError, ValueError):
            continue
        if end > start:
            events.append({'start_s': start, 'end_s': end, 'duration_s': end-start, 'midi': midi})
    events.sort(key=lambda x: x['start_s'])
    if len(events) < 4:
        raise ValueError('Insufficient valid note events.')
    durations = np.asarray([e['duration_s'] for e in events])
    median_duration = float(np.median(durations))
    candidates = []
    # Short-note candidates relative to the phrase's own duration distribution.
    for i, e in enumerate(events):
        if e['duration_s'] <= min(0.14, median_duration * 0.35):
            candidates.append({'type': 'short_grace_note_candidate', 'start_s': round(e['start_s'], 3),
                               'end_s': round(e['end_s'], 3), 'midi': e['midi'],
                               'reason': 'Short duration relative to the median note duration; not proof of a performed grace-note ornament.'})
    # Rapid pitch alternation patterns (possible trill-like figures).
    for i in range(len(events)-3):
        seq = events[i:i+4]
        pitches = [x['midi'] for x in seq]
        span = seq[-1]['end_s'] - seq[0]['start_s']
        if span <= 0.8 and pitches[0] == pitches[2] and pitches[1] == pitches[3] and abs(pitches[0]-pitches[1]) in (1,2):
            candidates.append({'type': 'rapid_alternation_trill_candidate', 'start_s': round(seq[0]['start_s'],3),
                               'end_s': round(seq[-1]['end_s'],3), 'pitches_midi': pitches,
                               'reason': 'Four rapid alternating note events; could also arise from tracking errors or stylistic repetition.'})
    # Three or more consecutive stepwise events as a run/ornamental flourish candidate.
    for i in range(len(events)-2):
        seq = events[i:i+3]
        diffs = np.diff([x['midi'] for x in seq])
        if np.all(np.abs(diffs) <= 2) and np.all(diffs != 0) and (np.all(diffs > 0) or np.all(diffs < 0)):
            span = seq[-1]['end_s'] - seq[0]['start_s']
            if span <= 0.9:
                candidates.append({'type': 'rapid_stepwise_run_candidate', 'start_s': round(seq[0]['start_s'],3),
                                   'end_s': round(seq[-1]['end_s'],3), 'intervals_semitones': diffs.astype(int).tolist(),
                                   'reason': 'Rapid stepwise note sequence; may be a melodic run rather than a named ornament.'})
    return {
        'note_event_count': len(events), 'median_note_duration_s': round(median_duration, 4),
        'candidates': candidates,
        'method': 'Rule-based screening of pYIN-derived monophonic note events using duration thresholds, rapid alternating pitches and short stepwise runs.',
        'limitations': [
            'Requires a clean isolated monophonic vocal or lead-instrument stem and accurate note-event extraction.',
            'The labels are candidate patterns only; they do not reliably distinguish trill, mordent, melisma, grace note or regional ornament terminology.',
            'Pitch-tracking errors, vibrato, melisma segmentation and note-boundary errors can create false positives or false negatives.',
            'Expert listening and manual score/transcription review are required, especially for Tunisian and Arabic ornamentation practice.'
        ]
    }


def analyze_intelligent_music(path):
    return {
        'harmony': analyze_harmony(path),
        'rhythm_intelligence': analyze_rhythm_intelligence(path),
        'timbre_descriptors': analyze_timbre_descriptors(path),
        'scope_note': 'Exploratory, interpretable descriptors. No trained instrument classifier or validated Tunisian rhythmic-cycle classifier is included in v0.6.0.'
    }


def analyze_rhythm_pattern(path, beats_per_bar=4, subdivisions=4, reference_pattern=None,
                           sample_rate=22050):
    """Build an onset-grid profile and optionally compare it with a user-supplied pattern.

    The beat track's first detected beat is treated as an arbitrary phase origin. A
    circular shift search therefore avoids pretending that the first detected beat is
    necessarily the musical downbeat. No named regional rhythm is inferred.
    """
    beats_per_bar = int(beats_per_bar)
    subdivisions = int(subdivisions)
    if beats_per_bar not in (2, 3, 4, 5, 6, 7, 8):
        raise ValueError('beats_per_bar must be between 2 and 8.')
    if subdivisions not in (2, 3, 4, 6, 8):
        raise ValueError('subdivisions must be one of 2, 3, 4, 6 or 8.')
    slots_per_bar = beats_per_bar * subdivisions
    if reference_pattern is not None:
        ref_check = np.asarray(reference_pattern, dtype=float)
        if ref_check.shape != (slots_per_bar,):
            raise ValueError(f'reference_pattern must contain exactly {slots_per_bar} values for this grid.')
        if np.any(~np.isfinite(ref_check)) or np.any(ref_check < 0) or not np.any(ref_check):
            raise ValueError('reference_pattern must contain finite non-negative values and at least one positive value.')

    y, sr = librosa.load(path, sr=sample_rate, mono=True, dtype=np.float32)
    if len(y) < sr * 4:
        raise ValueError('Rhythm pattern analysis requires at least 4 seconds of audio.')
    _, percussive = librosa.effects.hpss(y)
    hop = 256
    onset_env = librosa.onset.onset_strength(y=percussive, sr=sr, hop_length=hop)
    onset_frames = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr,
                                               hop_length=hop, backtrack=False)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=hop)
    _, beat_frames = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr,
                                              hop_length=hop, units='frames')
    beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
    if len(beat_times) < 3:
        raise ValueError('Could not estimate a sufficiently stable beat grid; try a clearer rhythmic or percussive stem.')

    slot_counts = np.zeros(slots_per_bar, dtype=float)
    assigned = 0
    for onset in onset_times:
        beat_index = int(np.searchsorted(beat_times, onset, side='right') - 1)
        if beat_index < 0 or beat_index >= len(beat_times) - 1:
            continue
        period = float(beat_times[beat_index + 1] - beat_times[beat_index])
        if period <= 0:
            continue
        fraction = (float(onset) - float(beat_times[beat_index])) / period
        if fraction < 0 or fraction >= 1.0:
            continue
        subdivision_index = int(np.floor(fraction * subdivisions + 0.5))
        if subdivision_index >= subdivisions:
            # A late onset near the next beat is assigned to the next beat.
            beat_index += 1
            subdivision_index = 0
        slot = (beat_index * subdivisions + subdivision_index) % slots_per_bar
        slot_counts[slot] += 1
        assigned += 1

    total = float(slot_counts.sum())
    profile = slot_counts / total if total else np.zeros_like(slot_counts)
    offbeat_indices = [i for i in range(slots_per_bar) if i % subdivisions != 0]
    offbeat_count = float(slot_counts[offbeat_indices].sum()) if offbeat_indices else 0.0
    beat_intervals = np.diff(beat_times)
    beat_cv = float(np.std(beat_intervals) / (np.mean(beat_intervals) + 1e-12)) if len(beat_intervals) > 2 else None

    comparison = None
    if reference_pattern is not None:
        ref = np.asarray(reference_pattern, dtype=float)
        if ref.shape != (slots_per_bar,):
            raise ValueError(f'reference_pattern must contain exactly {slots_per_bar} values for this grid.')
        if np.any(~np.isfinite(ref)) or np.any(ref < 0) or not np.any(ref):
            raise ValueError('reference_pattern must contain finite non-negative values and at least one positive value.')
        ref = ref / (np.linalg.norm(ref) + 1e-12)
        observed = profile / (np.linalg.norm(profile) + 1e-12)
        candidates = [float(np.dot(observed, np.roll(ref, shift))) for shift in range(slots_per_bar)]
        best_shift = int(np.argmax(candidates))
        comparison = {
            'best_circular_shift_slots': best_shift,
            'cosine_similarity': round(candidates[best_shift], 5),
            'interpretation': 'Similarity to the user-supplied reference pattern after circular phase alignment; not a named-rhythm classification.'
        }

    return {
        'beats_per_bar_assumed': beats_per_bar,
        'subdivisions_per_beat': subdivisions,
        'slots_per_bar': slots_per_bar,
        'onset_count': int(len(onset_times)),
        'onsets_assigned_to_beat_grid': int(assigned),
        'grid_profile_counts': [int(v) for v in slot_counts],
        'grid_profile_normalized': [round(float(v), 5) for v in profile],
        'offbeat_onset_ratio': round(offbeat_count / total, 5) if total else None,
        'beat_interval_cv': round(beat_cv, 5) if beat_cv is not None else None,
        'reference_comparison': comparison,
        'method': 'HPSS percussive component; spectral-flux onset detection; beat tracking; onset assignment to a user-selected meter/subdivision grid; optional cosine comparison to a user-supplied pattern with circular phase alignment.',
        'limitations': [
            'Meter and subdivision are user assumptions, not automatically recognized time signatures.',
            'The first detected beat is not guaranteed to be the bar downbeat; circular alignment addresses phase offset only, not beat-tracker errors.',
            'A high similarity applies only to the supplied numeric template and does not identify a Tunisian, Arabic or Maghrebi named rhythmic cycle.',
            'Beat tracking may select half-time, double-time or a competing pulse; review the grid by listening and, where possible, compare with a percussion stem or annotated score.'
        ]
    }

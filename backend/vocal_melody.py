"""Exploratory monophonic F0 tracking for an already isolated vocal stem."""
from pathlib import Path
import numpy as np
import librosa


def analyze_vocal_stem(path: str):
    y, sr = librosa.load(path, sr=16000, mono=True, dtype=np.float32)
    if len(y) < sr * 3:
        raise ValueError('Vocal stem must be at least 3 seconds long.')
    if len(y) > sr * 600:
        raise ValueError('Maximum vocal-stem duration is 10 minutes.')
    # pYIN is designed for predominantly monophonic F0 tracking. Run it on a
    # separated lead-vocal stem, not on a dense full mix.
    hop = 320
    f0, voiced_flag, voiced_prob = librosa.pyin(
        y, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C6'),
        sr=sr, frame_length=2048, hop_length=hop, fill_na=np.nan,
        resolution=0.1, max_transition_rate=24.0
    )
    times = librosa.times_like(f0, sr=sr, hop_length=hop)
    valid = np.isfinite(f0) & voiced_flag & (voiced_prob >= 0.60)
    midi = np.full(f0.shape, np.nan, dtype=float)
    midi[valid] = librosa.hz_to_midi(f0[valid])
    note_numbers = np.rint(midi[valid]).astype(int) if np.any(valid) else np.array([], dtype=int)
    pitch_classes = np.bincount(note_numbers % 12, minlength=12) if len(note_numbers) else np.zeros(12, dtype=int)
    note_names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']

    # Downsample contour for browser rendering and JSON payload size.
    stride = max(1, int(round(0.10 * sr / hop)))
    contour = []
    for i in range(0, len(f0), stride):
        contour.append({
            'time_s': round(float(times[i]), 3),
            'f0_hz': round(float(f0[i]), 2) if valid[i] else None,
            'midi': round(float(midi[i]), 2) if valid[i] else None,
            'voiced_probability': round(float(voiced_prob[i]), 3) if np.isfinite(voiced_prob[i]) else None
        })

    # Note-event runs: collapse repeated frames and preserve onset/offset estimates.
    events = []
    frame_notes = np.where(valid, np.rint(np.nan_to_num(midi, nan=-999)).astype(int), -999)
    start = None
    current = None
    for i, n in enumerate(frame_notes):
        if n != current:
            if current is not None and current >= 0 and start is not None:
                end = i - 1
                if end - start >= 2:
                    events.append({'start_s': round(float(times[start]), 3), 'end_s': round(float(times[end]), 3),
                                   'note': note_names[current % 12] + str(current // 12 - 1),
                                   'midi': int(current), 'median_f0_hz': round(float(np.nanmedian(f0[start:end+1])), 2)})
            current = int(n)
            start = i if n >= 0 else None
    if current is not None and current >= 0 and start is not None:
        end = len(frame_notes) - 1
        if end - start >= 2:
            events.append({'start_s': round(float(times[start]), 3), 'end_s': round(float(times[end]), 3),
                           'note': note_names[current % 12] + str(current // 12 - 1),
                           'midi': int(current), 'median_f0_hz': round(float(np.nanmedian(f0[start:end+1])), 2)})

    voiced_count = int(np.sum(valid))
    valid_f0 = f0[valid]
    return {
        'method': 'librosa.pyin on user-supplied isolated lead-vocal stem; 16 kHz mono; 100 ms contour sampling; 0.60 voiced-probability threshold.',
        'duration_s': round(float(len(y) / sr), 3),
        'sample_rate_hz': sr,
        'total_frames': int(len(f0)),
        'voiced_frames': voiced_count,
        'voiced_frame_percent': round(float(100 * voiced_count / max(1, len(f0))), 2),
        'median_f0_hz': round(float(np.median(valid_f0)), 2) if voiced_count else None,
        'median_midi': round(float(np.median(midi[valid])), 2) if voiced_count else None,
        'f0_range_hz': [round(float(np.percentile(valid_f0, 5)), 2), round(float(np.percentile(valid_f0, 95)), 2)] if voiced_count else None,
        'pitch_class_counts': {note_names[i]: int(v) for i, v in enumerate(pitch_classes)},
        'note_events': events[:3000],
        'contour': contour[:6000],
        'limitations': [
            'Requires a separated lead-vocal stem. Do not interpret pYIN applied to a dense stereo mix as the singer melody.',
            'pYIN estimates one predominant F0 per frame; backing vocals, vocal doubles, melisma, distortion and separation leakage can cause octave errors or missing notes.',
            'This is an estimated pitch contour, not a score transcription or proof of melodic borrowing. Verify passages by ear and, where needed, manually correct note events.'
        ]
    }

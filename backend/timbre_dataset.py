"""Auditable timbre-feature extraction for manually annotated research segments.

This module intentionally does not predict instrument identities. It extracts a
feature vector for a human-labelled segment so researchers can curate datasets
and later train/validate a classifier on properly separated recordings.
"""
from pathlib import Path
import numpy as np
import librosa


def extract_timbre_segment_features(path, start_s: float, end_s: float, sample_rate: int = 22050):
    start_s, end_s = float(start_s), float(end_s)
    if not np.isfinite(start_s) or not np.isfinite(end_s) or start_s < 0 or end_s <= start_s:
        raise ValueError("Segment start/end times are invalid.")
    duration = end_s - start_s
    if duration < 0.5:
        raise ValueError("Annotated segments must be at least 0.5 seconds long.")
    y, sr = librosa.load(path, sr=sample_rate, mono=True, offset=start_s, duration=duration, dtype=np.float32)
    actual_duration = len(y) / sr
    if actual_duration < 0.5:
        raise ValueError("The selected segment is outside the audio or shorter than 0.5 seconds.")
    hop = 256
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=hop)[0]
    bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr, hop_length=hop)[0]
    rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr, hop_length=hop, roll_percent=0.85)[0]
    flatness = librosa.feature.spectral_flatness(y=y, hop_length=hop)[0]
    zcr = librosa.feature.zero_crossing_rate(y, frame_length=2048, hop_length=hop)[0]
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=hop)
    contrast = librosa.feature.spectral_contrast(y=y, sr=sr, hop_length=hop)
    harmonic, percussive = librosa.effects.hpss(y)
    h_energy = float(np.mean(harmonic ** 2))
    p_energy = float(np.mean(percussive ** 2))
    total_hp = h_energy + p_energy
    envelope = rms / (float(np.max(rms)) + 1e-12)
    peak_idx = int(np.argmax(envelope)) if len(envelope) else 0
    attack_s = peak_idx * hop / sr
    tail = envelope[peak_idx:]
    decay_20db_s = None
    below = np.where(tail <= 0.1)[0] if len(tail) else np.array([])
    if len(below):
        decay_20db_s = round(float(below[0] * hop / sr), 4)
    def stats(values):
        values = np.asarray(values, dtype=float)
        return {"mean": round(float(np.mean(values)), 6), "std": round(float(np.std(values)), 6)}
    return {
        "segment_duration_s": round(actual_duration, 4),
        "rms": stats(rms),
        "spectral_centroid_hz": stats(centroid),
        "spectral_bandwidth_hz": stats(bandwidth),
        "spectral_rolloff_85_hz": stats(rolloff),
        "spectral_flatness": stats(flatness),
        "zero_crossing_rate": stats(zcr),
        "mfcc_13": [stats(mfcc[i]) for i in range(13)],
        "spectral_contrast_bands": [stats(contrast[i]) for i in range(contrast.shape[0])],
        "hpss_harmonic_energy_ratio": round(h_energy / (total_hp + 1e-12), 6),
        "hpss_percussive_energy_ratio": round(p_energy / (total_hp + 1e-12), 6),
        "envelope_attack_time_s": round(float(attack_s), 4),
        "envelope_decay_to_minus20db_s": decay_20db_s,
        "method": "Mono segment; 22.05 kHz resampling; RMS, spectral centroid/bandwidth/85% rolloff/flatness, ZCR, 13 MFCC, spectral contrast, HPSS energy ratio and RMS-envelope attack/decay proxies."
    }

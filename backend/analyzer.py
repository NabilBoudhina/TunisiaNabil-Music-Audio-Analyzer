"""Research-oriented audio analysis. Values are measurements, not quality scores."""
from pathlib import Path
import numpy as np
import librosa
import pyloudnorm as pyln
from scipy.signal import resample_poly, welch

BANDS = [(20, 60, 'sub_bass'), (60, 120, 'bass'), (120, 250, 'low_mid'),
         (250, 500, 'mid_low'), (500, 2000, 'midrange'),
         (2000, 5000, 'presence'), (5000, 10000, 'high'), (10000, 20000, 'air')]

def db20(x):
    return float(20 * np.log10(max(float(x), 1e-12)))

def true_peak_dbfs(channels, oversample=4):
    peak = 0.0
    for ch in channels:
        up = resample_poly(np.asarray(ch, dtype=np.float64), oversample, 1)
        peak = max(peak, float(np.max(np.abs(up))))
    return db20(peak)

def loudness_range_approx(channels, sr, integrated_lufs):
    """Approximate LRA from 3 s short-term blocks; not a certified EBU meter."""
    n = int(3 * sr)
    if channels.shape[1] < n:
        return None
    vals = []
    meter = pyln.Meter(sr)
    for start in range(0, channels.shape[1] - n + 1, max(1, n // 2)):
        block = channels[:, start:start+n].T
        try:
            v = float(meter.integrated_loudness(block))
            if np.isfinite(v) and v > max(-70, integrated_lufs - 20):
                vals.append(v)
        except Exception:
            pass
    if len(vals) < 2:
        return None
    return float(np.percentile(vals, 95) - np.percentile(vals, 10))

def analyze_audio(path, original_name):
    y, sr = librosa.load(path, sr=None, mono=False, dtype=np.float64)
    channels = y[np.newaxis, :] if y.ndim == 1 else y
    mono = np.mean(channels, axis=0)
    peak = float(np.max(np.abs(channels)))
    rms_ch = np.sqrt(np.mean(channels ** 2, axis=1))
    rms = float(np.sqrt(np.mean(channels ** 2)))
    integrated = None
    lra = None
    try:
        meter = pyln.Meter(sr)
        integrated = float(meter.integrated_loudness(channels.T))
        lra = loudness_range_approx(channels, sr, integrated)
    except Exception:
        pass
    # Welch power spectrum, averaged over channels.
    freqs, ps = welch(channels, fs=sr, nperseg=min(8192, channels.shape[1]), axis=1)
    power = np.mean(ps, axis=0)
    total = float(np.sum(power)) or 1e-20
    band_energy = {}
    for lo, hi, name in BANDS:
        mask = (freqs >= lo) & (freqs < min(hi, sr/2))
        e = float(np.sum(power[mask])) if np.any(mask) else 0.0
        band_energy[name] = {
            'relative_energy_db': round(db20(np.sqrt(e / total)), 2),
            'energy_percent': round(100 * e / total, 3)
        }
    centroid = librosa.feature.spectral_centroid(y=mono, sr=sr)
    bandwidth = librosa.feature.spectral_bandwidth(y=mono, sr=sr)
    rolloff = librosa.feature.spectral_rolloff(y=mono, sr=sr, roll_percent=0.85)
    flatness = librosa.feature.spectral_flatness(y=mono)
    tempo = librosa.feature.tempo(y=mono, sr=sr)
    result = {
        'file_name': original_name, 'sample_rate_hz': int(sr), 'channels': int(channels.shape[0]),
        'duration_seconds': round(mono.size / sr, 3),
        'sample_peak_dbfs': round(db20(peak), 3),
        'true_peak_dbfs_4x': round(true_peak_dbfs(channels), 3),
        'rms_dbfs': round(db20(rms), 3),
        'crest_factor_db': round(db20(peak) - db20(rms), 3),
        'integrated_lufs_ebu_r128': round(integrated, 3) if integrated is not None else None,
        'lra_approx_lu': round(lra, 2) if lra is not None else None,
        'spectral_centroid_hz_mean': round(float(np.mean(centroid)), 2),
        'spectral_bandwidth_hz_mean': round(float(np.mean(bandwidth)), 2),
        'spectral_rolloff_85_hz_mean': round(float(np.mean(rolloff)), 2),
        'spectral_flatness_mean': round(float(np.mean(flatness)), 6),
        'estimated_tempo_bpm': round(float(np.mean(tempo)), 2),
        'frequency_bands': band_energy,
        'channel_rms_dbfs': [round(db20(x), 3) for x in rms_ch],
        'measurement_notes': [
            'Integrated LUFS uses a BS.1770/EBU R128-style meter (pyloudnorm).',
            'True Peak is a 4x oversampled estimate; encoder-dependent inter-sample peaks may differ.',
            'LRA is an approximation from 3-second blocks, not a certified EBU Tech 3342 implementation.',
            'Tempo is an algorithmic estimate and must be checked against musical meter and listening.',
            'Relative band energy is descriptive; it is not an EQ curve or a mastering-quality score.'
        ]
    }
    if channels.shape[0] >= 2:
        left, right = channels[0], channels[1]
        corr = float(np.corrcoef(left, right)[0, 1]) if np.std(left) and np.std(right) else 0.0
        mid, side = (left + right) / 2, (left - right) / 2
        result.update({
            'stereo_correlation': round(corr, 4),
            'mid_rms_dbfs': round(db20(np.sqrt(np.mean(mid**2))), 3),
            'side_rms_dbfs': round(db20(np.sqrt(np.mean(side**2))), 3),
            'side_to_mid_db': round(db20(np.sqrt(np.mean(side**2))) - db20(np.sqrt(np.mean(mid**2))), 3)
        })
    return result

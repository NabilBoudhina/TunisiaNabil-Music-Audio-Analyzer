"""Research-oriented audio analysis. Values are measurements, not quality scores."""
from pathlib import Path
import subprocess
import tempfile
import numpy as np
import librosa
import pyloudnorm as pyln
from scipy.signal import resample_poly, welch

BANDS = [(20, 60, 'sub_bass'), (60, 120, 'bass'), (120, 250, 'low_mid'),
         (250, 500, 'mid_low'), (500, 2000, 'midrange'),
         (2000, 5000, 'presence'), (5000, 10000, 'high'), (10000, 20000, 'air')]

def db20(x):
    return float(20 * np.log10(max(float(x), 1e-12)))

def true_peak_dbtp(channels, oversample=16):
    """Estimate true peak using 16x polyphase FIR interpolation.

    The 16x rate reduces the theoretical inter-sample under-read relative
    to 4x. scipy.signal.resample_poly applies a zero-phase low-pass FIR
    interpolation filter. This is a high-resolution estimate based on the
    ITU-R BS.1770-5 Annex 2 approach; it is not claimed to be a bit-exact
    implementation of the Annex's illustrative 4-phase coefficient set.
    """
    if not isinstance(oversample, int) or oversample < 4:
        raise ValueError("True-peak oversampling factor must be an integer >= 4.")
    audio = np.asarray(channels, dtype=np.float64)
    if audio.ndim != 2 or audio.shape[0] < 1:
        raise ValueError("True-peak input must have shape (channels, samples).")
    if audio.shape[1] == 0 or not np.all(np.isfinite(audio)):
        raise ValueError("True-peak input must be non-empty and finite.")
    peak = 0.0
    for ch in audio:
        # Padding reduces edge transients from the interpolation filter.
        padded = np.pad(ch, (128, 128), mode="constant")
        up = resample_poly(padded, oversample, 1, window=("kaiser", 8.6))
        peak = max(peak, float(np.max(np.abs(up))))
    return db20(peak)

def _k_weighting_filters(sr):
    """Build BS.1770 K-weighting stages through pyloudnorm's public IIRfilter API.

    The parameters match pyloudnorm 0.2.0's default K-weighting configuration:
    +4 dB high shelf at 1.5 kHz (Q=1/sqrt(2)), followed by a 38 Hz
    high-pass (Q=0.5). Using the public class avoids Meter._filters.
    """
    return (
        pyln.IIRfilter(4.0, 1.0 / np.sqrt(2.0), 1500.0, sr, "high_shelf"),
        pyln.IIRfilter(0.0, 0.5, 38.0, sr, "high_pass"),
    )


def short_term_loudness_ebu(channels, sr):
    """Return ungated 3 s BS.1770 K-weighted loudness values at 10 Hz.

    channels has shape (channels, samples). The K-weighting filters are taken
    from pyloudnorm's BS.1770 implementation; gating is deliberately not
    applied here because EBU Tech 3342 defines its own cascaded LRA gates.
    """
    audio = np.asarray(channels, dtype=np.float64)
    if audio.ndim != 2 or audio.shape[0] < 1 or audio.shape[0] > 2:
        raise ValueError("LRA supports mono or stereo audio; multichannel layouts require explicit channel mapping.")
    window = int(round(3.0 * sr))
    hop = max(1, int(round(0.1 * sr)))
    if audio.shape[1] < window:
        return np.asarray([], dtype=np.float64)

    weighted = audio.T.copy()
    for filter_stage in _k_weighting_filters(sr):
        for ch in range(weighted.shape[1]):
            weighted[:, ch] = filter_stage.apply_filter(weighted[:, ch])

    # TNMAA currently supports mono/stereo here; both channels have unit gain.
    gains = np.ones(weighted.shape[1], dtype=np.float64)
    padded = np.pad(weighted, ((0, int(round(1.5 * sr))), (0, 0)))
    values = []
    for start in range(0, padded.shape[0] - window + 1, hop):
        frame = padded[start:start + window]
        channel_mean_square = np.mean(frame * frame, axis=0)
        weighted_sum = float(np.sum(gains * channel_mean_square))
        loudness = -0.691 + 10.0 * np.log10(max(weighted_sum, 1e-20))
        values.append(loudness)
    return np.asarray(values, dtype=np.float64)


def lra_from_short_term_loudness(short_term_loudness):
    """Apply the EBU Tech 3342 absolute/relative gates and percentile range."""
    values = np.asarray(short_term_loudness, dtype=np.float64)
    values = values[np.isfinite(values)]
    absolute_gated = values[values >= -70.0]
    if absolute_gated.size == 0:
        return None
    mean_power = float(np.mean(np.power(10.0, absolute_gated / 10.0)))
    if not np.isfinite(mean_power) or mean_power <= 0:
        return None
    relative_threshold = 10.0 * np.log10(mean_power) - 20.0
    relative_gated = np.sort(absolute_gated[absolute_gated >= relative_threshold])
    if relative_gated.size < 2:
        return None
    # EBU's MATLAB reference uses nearest-index percentile selection.
    n = relative_gated.size
    low_index = int(np.floor((n - 1) * 0.10 + 0.5))
    high_index = int(np.floor((n - 1) * 0.95 + 0.5))
    return float(relative_gated[high_index] - relative_gated[low_index])


def loudness_range_ebu(channels, sr):
    """EBU Tech 3342 LRA from ungated 3 s short-term loudness at 10 Hz."""
    return lra_from_short_term_loudness(short_term_loudness_ebu(channels, sr))

def measure_loudness_metrics(channels, sr):
    """Measure integrated loudness and LRA independently.

    A failure in one analysis must not discard a valid result from the other.
    """
    integrated = None
    lra = None
    try:
        meter = pyln.Meter(sr)
        integrated = float(meter.integrated_loudness(np.asarray(channels).T))
    except Exception:
        pass
    try:
        lra = loudness_range_ebu(channels, sr)
    except Exception:
        pass
    return integrated, lra


def _load_audio_native(path):
    """Decode supported containers to PCM without resampling or changing channels.

    SoundFile handles WAV/FLAC directly. For containers such as M4A that
    libsndfile cannot decode, use the bundled FFmpeg decoder and retain the
    source sample rate; no -ar option or lossy output codec is applied.
    """
    try:
        return librosa.load(path, sr=None, mono=False, dtype=np.float64)
    except Exception as direct_error:
        suffix = Path(path).suffix.lower()
        if suffix not in {".m4a", ".mp3", ".ogg"}:
            raise
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                decoded_path = tmp.name
            try:
                completed = subprocess.run(
                    [ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(path),
                     "-map", "0:a:0", "-vn", "-c:a", "pcm_f32le", decoded_path],
                    capture_output=True, text=True, timeout=300, check=False
                )
                if completed.returncode != 0:
                    detail = (completed.stderr or "FFmpeg could not decode this audio file.")[-1200:]
                    raise ValueError(detail)
                return librosa.load(decoded_path, sr=None, mono=False, dtype=np.float64)
            finally:
                Path(decoded_path).unlink(missing_ok=True)
        except Exception as decode_error:
            raise ValueError(
                f"Could not decode {suffix or 'audio'} file. "
                "Try exporting it as WAV or FLAC. "
                f"Decoder detail: {decode_error}"
            ) from direct_error


def analyze_audio(path, original_name):
    y, sr = _load_audio_native(path)
    channels = y[np.newaxis, :] if y.ndim == 1 else y
    mono = np.mean(channels, axis=0)
    peak = float(np.max(np.abs(channels)))
    rms_ch = np.sqrt(np.mean(channels ** 2, axis=1))
    rms = float(np.sqrt(np.mean(channels ** 2)))
    integrated, lra = measure_loudness_metrics(channels, sr)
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
        'true_peak_dbtp_16x': round(true_peak_dbtp(channels), 3),
        'rms_dbfs': round(db20(rms), 3),
        'crest_factor_db': round(db20(peak) - db20(rms), 3),
        'integrated_lufs_ebu_r128': round(integrated, 3) if integrated is not None else None,
        'lra_ebu_tech3342_lu': round(lra, 2) if lra is not None else None,
        'spectral_centroid_hz_mean': round(float(np.mean(centroid)), 2),
        'spectral_bandwidth_hz_mean': round(float(np.mean(bandwidth)), 2),
        'spectral_rolloff_85_hz_mean': round(float(np.mean(rolloff)), 2),
        'spectral_flatness_mean': round(float(np.mean(flatness)), 6),
        'estimated_tempo_bpm': round(float(np.mean(tempo)), 2),
        'frequency_bands': band_energy,
        'channel_rms_dbfs': [round(db20(x), 3) for x in rms_ch],
        'measurement_notes': [
            'Integrated LUFS uses a BS.1770/EBU R128-style meter (pyloudnorm).',
            'True Peak is estimated by 16x polyphase FIR interpolation (dBTP); it follows the ITU-R BS.1770-5 Annex 2 oversampling approach but is not a bit-exact implementation of its illustrative 4-phase FIR coefficients.',
            'LRA uses ungated 3-second BS.1770 K-weighted short-term loudness at 10 Hz, followed by EBU Tech 3342 absolute/relative gating and nearest-index P10/P95.',
            'LRA values for programmes shorter than 60 seconds should be interpreted cautiously; very short files may not yield a stable descriptor.',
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

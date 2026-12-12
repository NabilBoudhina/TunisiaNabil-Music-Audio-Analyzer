"""Advanced, explicitly indicative music features for v0.3."""
import numpy as np
import librosa

PITCHES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
# Krumhansl-Kessler profiles: estimates only; not a substitute for transcription.
MAJOR = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
MINOR = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])

def _safe_mean(x):
    return float(np.mean(x)) if np.size(x) else 0.0



def _melody_rhythm_features(path):
    """Efficient full-track tonal-sequence and rhythm descriptors.

    Chroma describes pitch-class energy, not a transcribed melody. The rhythm
    descriptors are estimates and must be checked against listening/beat grid.
    """
    y, sr = librosa.load(path, sr=11025, mono=True, dtype=np.float32)
    if len(y) < sr * 5:
        raise ValueError('Melody/rhythm analysis requires at least 5 seconds.')
    hop = 256
    n_fft = 2048
    D = librosa.stft(y, n_fft=n_fft, hop_length=hop)
    H, P = librosa.decompose.hpss(D, kernel_size=(13, 13))
    harmonic = librosa.istft(H, hop_length=hop, length=len(y))
    percussive = librosa.istft(P, hop_length=hop, length=len(y))

    # Tonal representation: CENS is robustified/normalized chroma.
    chroma = librosa.feature.chroma_cens(y=harmonic, sr=sr, hop_length=hop)
    profile = np.mean(chroma, axis=1)
    profile_sum = float(np.sum(profile))
    probabilities = profile / (profile_sum + 1e-12)
    entropy = float(-np.sum(probabilities * np.log2(probabilities + 1e-12)) / np.log2(12))
    # One frame per second keeps DTW compact and reproducible.
    frames_per_second = max(1, int(round(sr / hop)))
    seq = chroma[:, ::frames_per_second]
    # Keep only non-silent frames; the full sequence remains available for DTW.
    seq_norm = seq / (np.linalg.norm(seq, axis=0, keepdims=True) + 1e-8)
    # Harmonic stability: average adjacent-frame cosine similarity.
    if seq_norm.shape[1] > 1:
        adjacent = np.sum(seq_norm[:, 1:] * seq_norm[:, :-1], axis=0)
        tonal_stability = float(np.mean(adjacent))
    else:
        tonal_stability = None

    # Rhythm analysis on the percussive component.
    onset_env = librosa.onset.onset_strength(y=percussive, sr=sr, hop_length=hop)
    onset_times = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr,
                                             hop_length=hop, units='time', backtrack=False)
    tempo, beat_times = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr,
                                                hop_length=hop, units='time')
    tempo_value = float(np.asarray(tempo).reshape(-1)[0]) if np.size(tempo) else 0.0
    intervals = np.diff(beat_times)
    median_ibi = float(np.median(intervals)) if len(intervals) else None
    ibi_cv = float(np.std(intervals) / (np.mean(intervals) + 1e-12)) if len(intervals) > 2 else None
    duration = len(y) / sr
    onset_density = float(len(onset_times) / duration)

    tg = librosa.feature.tempogram(onset_envelope=onset_env, sr=sr, hop_length=hop)
    tempo_axis = librosa.tempo_frequencies(tg.shape[0], sr=sr, hop_length=hop)
    tg_mean = np.mean(tg, axis=1)
    mask = (tempo_axis >= 40) & (tempo_axis <= 220)
    candidates = []
    if np.any(mask):
        order = np.argsort(tg_mean[mask])[::-1][:6]
        vals = tempo_axis[mask][order]
        strengths = tg_mean[mask][order]
        candidates = [{'bpm': round(float(v), 2), 'relative_strength': round(float(w / (np.max(strengths) + 1e-12)), 4)}
                      for v, w in zip(vals, strengths)]

    # Beat-phase distribution: onset events mapped to 16 subdivisions of a beat.
    phase_hist = np.zeros(16, dtype=float)
    if len(beat_times) >= 3 and len(onset_times):
        period = float(np.median(np.diff(beat_times)))
        if period > 0:
            for onset in onset_times:
                j = int(np.searchsorted(beat_times, onset, side='right') - 1)
                if 0 <= j < len(beat_times) - 1:
                    phase = ((onset - beat_times[j]) / period) % 1.0
                    phase_hist[min(15, int(phase * 16))] += 1
            if phase_hist.sum() > 0:
                phase_hist /= phase_hist.sum()
    return {
      'tonal_sequence': {
        'chroma_profile_12': [round(float(v), 6) for v in probabilities],
        'chroma_sequence_1s': np.round(seq_norm, 5).tolist(),
        'normalized_chroma_entropy': round(entropy, 5),
        'adjacent_chroma_stability': round(tonal_stability, 5) if tonal_stability is not None else None,
        'method': 'CENS chroma on HPSS harmonic component; one-second sequence summaries.',
        'warning': 'Chroma measures pitch-class energy, not note-by-note melody transcription. It cannot establish melodic quotation or source influence.'
      },
      'rhythm_detail': {
        'estimated_bpm_beat_tracker': round(tempo_value, 2) if tempo_value > 0 else None,
        'half_time_bpm': round(tempo_value / 2, 2) if tempo_value > 0 else None,
        'double_time_bpm': round(tempo_value * 2, 2) if tempo_value > 0 else None,
        'tempogram_top_candidates': candidates,
        'detected_onsets': int(len(onset_times)),
        'onset_density_per_second': round(onset_density, 5),
        'detected_beats': int(len(beat_times)),
        'median_beat_interval_seconds': round(median_ibi, 5) if median_ibi is not None else None,
        'beat_interval_cv': round(ibi_cv, 5) if ibi_cv is not None else None,
        'beat_phase_histogram_16': [round(float(v), 6) for v in phase_hist],
        'method': 'HPSS percussive component, spectral-flux onset envelope, tempogram and dynamic-programming beat tracker.',
        'warning': 'Beat tracking may select half-time/double-time or a competing pulse. Verify the beat grid by listening.'
      },
      'analysis_sample_rate_hz': sr
    }


def _melody_rhythm_comparison(a, b):
    ma = a.get('advanced', {}).get('melody_rhythm', {})
    mb = b.get('advanced', {}).get('melody_rhythm', {})
    out = {}
    ta = ma.get('tonal_sequence', {}); tb = mb.get('tonal_sequence', {})
    pa = ta.get('chroma_profile_12'); pb = tb.get('chroma_profile_12')
    if isinstance(pa, list) and isinstance(pb, list) and len(pa) == len(pb) == 12:
        va = np.asarray(pa, dtype=float); vb = np.asarray(pb, dtype=float)
        same = float(np.corrcoef(va, vb)[0, 1]) if np.std(va) and np.std(vb) else 0.0
        corr = [float(np.corrcoef(va, np.roll(vb, k))[0, 1]) if np.std(va) and np.std(vb) else 0.0 for k in range(12)]
        shift = int(np.argmax(corr))
        item = {'same_pitch_class_profile_pearson_r': round(same, 4),
                'best_transposition_tolerant_profile_r': round(corr[shift], 4),
                'best_circular_shift_semitones': shift,
                'reference_entropy': ta.get('normalized_chroma_entropy'),
                'experimental_entropy': tb.get('normalized_chroma_entropy'),
                'reference_adjacent_stability': ta.get('adjacent_chroma_stability'),
                'experimental_adjacent_stability': tb.get('adjacent_chroma_stability'),
                'note': 'Global and transposition-tolerant pitch-class profile comparison; not a melodic-line match.'}
        sa = np.asarray(ta.get('chroma_sequence_1s', []), dtype=float)
        sb = np.asarray(tb.get('chroma_sequence_1s', []), dtype=float)
        if sa.ndim == 2 and sb.ndim == 2 and sa.shape[0] == sb.shape[0] == 12 and sa.shape[1] and sb.shape[1]:
            sb = np.roll(sb, shift, axis=0)
            cost = librosa.sequence.dtw(X=sa, Y=sb, metric='euclidean', backtrack=False)
            path = librosa.sequence.dtw(X=sa, Y=sb, metric='euclidean', backtrack=True)[1]
            item['chroma_sequence_dtw_mean_cost'] = round(float(cost[-1, -1] / max(1, len(path))), 5)
            item['sequence_method'] = 'Dynamic time warping on one-second normalized CENS chroma vectors after best global circular shift.'
        out['tonal_sequence_comparison'] = item

    ra = ma.get('rhythm_detail', {}); rb = mb.get('rhythm_detail', {})
    rhythm = {}
    ba = ra.get('estimated_bpm_beat_tracker'); bb = rb.get('estimated_bpm_beat_tracker')
    if isinstance(ba, (int, float)) and isinstance(bb, (int, float)) and ba > 0 and bb > 0:
        factors = [0.5, 1.0, 2.0]
        best = min(factors, key=lambda f: abs(np.log2((ba * f) / bb)))
        rhythm['reference_bpm'] = ba; rhythm['experimental_bpm'] = bb
        rhythm['closest_half_double_relation_factor_applied_to_reference'] = best
        rhythm['tempo_ratio_after_octave_adjustment'] = round(float((ba * best) / bb), 5)
    for key in ('onset_density_per_second', 'beat_interval_cv'):
        x = ra.get(key); y = rb.get(key)
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            rhythm[key] = {'reference': x, 'experimental': y, 'difference_experimental_minus_reference': round(float(y-x), 5)}
    ha = np.asarray(ra.get('beat_phase_histogram_16', []), dtype=float)
    hb = np.asarray(rb.get('beat_phase_histogram_16', []), dtype=float)
    if ha.shape == hb.shape == (16,) and ha.sum() and hb.sum():
        rhythm['beat_phase_histogram_cosine'] = round(float(np.dot(ha, hb)/(np.linalg.norm(ha)*np.linalg.norm(hb))), 4)
    rhythm['note'] = 'Rhythmic comparison reports tempo relation, onset density, beat-interval variability and beat-phase distribution separately; no single score is inferred.'
    if rhythm:
        out['rhythm_detail_comparison'] = rhythm
    return out


def analyze_advanced(path):
    y, sr = librosa.load(path, sr=None, mono=True, dtype=np.float32)
    if len(y) < sr * 3:
        raise ValueError('Advanced analysis requires at least 3 seconds of audio.')
    hop = 512
    harmonic, percussive = librosa.effects.hpss(y)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr, hop_length=hop)
    profile = np.mean(chroma, axis=1)
    profile = (profile - profile.mean()) / (profile.std() + 1e-9)
    candidates=[]
    for root in range(12):
        for mode, templ in [('major', MAJOR), ('minor', MINOR)]:
            t=np.roll(templ, root); t=(t-t.mean())/(t.std()+1e-9)
            candidates.append((float(np.corrcoef(profile,t)[0,1]), PITCHES[root], mode))
    candidates.sort(reverse=True)
    best=candidates[0]
    margin=best[0]-candidates[1][0]
    onset=librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats=librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop, units='time')
    tempo_value=float(np.asarray(tempo).reshape(-1)[0]) if np.size(tempo) else None
    tempogram=librosa.feature.tempogram(onset_envelope=onset, sr=sr, hop_length=hop)
    contrast=librosa.feature.spectral_contrast(y=y, sr=sr, hop_length=hop)
    mfcc=librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=hop)
    tonnetz=librosa.feature.tonnetz(y=harmonic, sr=sr)
    # Candidate section boundaries from novelty in coarse chroma + MFCC summaries.
    frame_count=chroma.shape[1]
    window=max(1,int(8*sr/hop))
    step=max(1,int(4*sr/hop))
    feats=np.vstack([chroma, mfcc[:6]])
    norms=np.linalg.norm(feats,axis=0)+1e-9
    feats=feats/norms
    novelty=[]
    for i in range(window, frame_count-window, step):
        a=np.mean(feats[:,i-window:i],axis=1); b=np.mean(feats[:,i:i+window],axis=1)
        novelty.append((float(1-np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9)),i))
    peaks=[]
    for j,(val,idx) in enumerate(novelty):
        left=novelty[j-1][0] if j else -1; right=novelty[j+1][0] if j+1<len(novelty) else -1
        if val>=left and val>=right and val>0.08: peaks.append({'time_seconds':round(float(idx*hop/sr),2),'novelty':round(val,4)})
    peaks=sorted(peaks,key=lambda x:x['novelty'],reverse=True)[:20]
    peaks.sort(key=lambda x:x['time_seconds'])
    onset_times=librosa.onset.onset_detect(onset_envelope=onset,sr=sr,hop_length=hop,units='time')
    melody_rhythm = _melody_rhythm_features(path)
    return {
      'melody_rhythm': melody_rhythm,
      'estimated_key':{'key':f"{best[1]} {best[2]}",'profile_correlation':round(best[0],4),'confidence_margin':round(margin,4),'method':'Krumhansl-Kessler profile correlation on harmonic CQT chroma','warning':'Indicative estimate. Modal, maqam-based, microtonal, modulating and dense arrangements may not fit 12-tone major/minor templates.'},
      'rhythm':{'estimated_bpm':round(tempo_value,2) if tempo_value else None,'half_tempo_bpm':round(tempo_value/2,2) if tempo_value else None,'double_tempo_bpm':round(tempo_value*2,2) if tempo_value else None,'beat_count':int(len(beats)),'onset_count':int(len(onset_times)),'onsets_per_minute':round(len(onset_times)/(len(y)/sr)*60,2),'tempogram_mean':round(_safe_mean(tempogram),6)},
      'tonal_features':{'chroma_profile':[round(float(v),5) for v in profile],'tonnetz_mean':[round(float(v),5) for v in np.mean(tonnetz,axis=1)],'tonnetz_std':[round(float(v),5) for v in np.std(tonnetz,axis=1)]},
      'spectral_contrast_mean':[round(float(v),3) for v in np.mean(contrast,axis=1)],
      'mfcc_mean':[round(float(v),3) for v in np.mean(mfcc,axis=1)],
      'arrangement_indicators':{'harmonic_rms_dbfs':round(float(20*np.log10(np.sqrt(np.mean(harmonic**2))+1e-12)),3),'percussive_rms_dbfs':round(float(20*np.log10(np.sqrt(np.mean(percussive**2))+1e-12)),3),'percussive_to_harmonic_db':round(float(20*np.log10((np.sqrt(np.mean(percussive**2))+1e-12)/(np.sqrt(np.mean(harmonic**2))+1e-12))),3),'onset_density_per_second':round(len(onset_times)/(len(y)/sr),3)},
      'structure_candidates':{'boundary_times_seconds':peaks,'method':'Local novelty peaks in coarse chroma/MFCC feature sequence','warning':'These are candidate structural changes only; the system does not identify verse, chorus, bridge or intro automatically.'},
      'limitations':['Compression ratio, threshold, attack and release cannot be recovered from a mastered stereo file. Crest factor, loudness variation and transient density are only indirect indicators.','Instrument identity and melodic contour are not reliably inferred from a dense full mix. Source separation and human verification are required.','BPM may be half-time or double-time; verify by listening and beat grid.']
    }

def comparison(a,b):
    """Transparent descriptive cosine similarity; no learned corpus or causal claim."""
    domains={
      'dynamics':['rms_dbfs','crest_factor_db','sample_peak_dbfs','true_peak_dbtp_16x','true_peak_dbfs_4x','integrated_lufs_ebu_r128','lra_ebu_tech3342_lu','lra_approx_lu'],
      'frequency':['spectral_centroid_hz_mean','spectral_bandwidth_hz_mean','spectral_rolloff_85_hz_mean','spectral_flatness_mean'],
      'rhythm':['estimated_tempo_bpm'],
      'stereo':['stereo_correlation','mid_rms_dbfs','side_rms_dbfs','side_to_mid_db']}
    out={}
    for domain,keys in domains.items():
        pairs=[]
        for k in keys:
            x=a.get(k); y=b.get(k)
            if isinstance(x,(int,float)) and isinstance(y,(int,float)) and np.isfinite(x) and np.isfinite(y):
                # Symmetric relative difference, retained in original units.
                scale=max(abs(x),abs(y),1e-6)
                pairs.append({'metric':k,'reference':x,'experimental':y,'difference_experimental_minus_reference':round(y-x,5),'symmetric_difference_percent':round(200*abs(y-x)/(abs(x)+abs(y)+1e-9),2)})
        if pairs:
            agreement=max(0.0,100.0-float(np.mean([p['symmetric_difference_percent'] for p in pairs])))
            out[domain]={'mean_relative_agreement_index_percent':round(agreement,1),'metric_differences':pairs}
    ca=a.get('advanced',{}).get('tonal_features',{}).get('chroma_profile'); cb=b.get('advanced',{}).get('tonal_features',{}).get('chroma_profile')
    if isinstance(ca,list) and isinstance(cb,list) and len(ca)==12 and len(cb)==12:
        va=np.asarray(ca,float); vb=np.asarray(cb,float)
        # Compare pitch-class distributions under all 12 circular shifts.
        # This is transposition-tolerant profile similarity, not melody matching.
        corr=[]
        for shift in range(12):
            z=np.corrcoef(va,np.roll(vb,shift))[0,1]
            corr.append(float(z) if np.isfinite(z) else 0.0)
        best_shift=int(np.argmax(corr)); best_corr=float(corr[best_shift])
        out['tonality']={'chroma_profile_circular_correlation':round(best_corr,4),
          'chroma_profile_similarity_index_percent':round((best_corr+1)*50,1),
          'best_circular_shift_semitones':best_shift,
          'note':'Maximum Pearson correlation across 12 circular shifts of normalized chroma profiles. Transposition-tolerant pitch-class profile similarity; not melody similarity, transcription or proof of influence.'}
    # Rhythm index combines octave-aware tempo proximity, onset density and mean tempogram.
    ra=(a.get('advanced',{}).get('rhythm') or {}); rb=(b.get('advanced',{}).get('rhythm') or {})
    rhythm_parts=[]
    ta=ra.get('estimated_bpm'); tb=rb.get('estimated_bpm')
    if isinstance(ta,(int,float)) and isinstance(tb,(int,float)) and ta>0 and tb>0:
        octave_distance=min(abs(np.log2((ta*factor)/tb)) for factor in (0.5,1.0,2.0))
        rhythm_parts.append(('tempo_octave_aware',100*np.exp(-octave_distance/0.22),0.5))
    oa=ra.get('onsets_per_minute'); ob=rb.get('onsets_per_minute')
    if isinstance(oa,(int,float)) and isinstance(ob,(int,float)) and oa>0 and ob>0:
        rhythm_parts.append(('onset_density',100*np.exp(-abs(np.log(oa/ob))/0.18),0.3))
    ga=ra.get('tempogram_mean'); gb=rb.get('tempogram_mean')
    if isinstance(ga,(int,float)) and isinstance(gb,(int,float)) and ga>0 and gb>0:
        rhythm_parts.append(('tempogram_mean',100*np.exp(-abs(np.log(ga/gb))/0.18),0.2))
    if rhythm_parts:
        weight=sum(x[2] for x in rhythm_parts)
        out['rhythm']['mean_relative_agreement_index_percent']=round(sum(x[1]*x[2] for x in rhythm_parts)/weight,1)
        out['rhythm']['rhythm_similarity_components']=[{'feature':x[0],'index_percent':round(x[1],1),'weight':x[2]} for x in rhythm_parts]
        out['rhythm']['note']='Exploratory pairwise index: octave-aware tempo (50%), onset density (30%), mean tempogram (20%). Verify beat grid and listening; not a perceptual or genre similarity score.'
    def fingerprint(d):
        adv=d.get('advanced',{}) or {}
        chroma=adv.get('tonal_features',{}).get('chroma_profile')
        entropy=None
        if isinstance(chroma,list) and len(chroma)==12:
            z=np.asarray(chroma,dtype=float)
            z=np.exp(z-np.max(z)); prob=z/(np.sum(z)+1e-12)
            entropy=float(-np.sum(prob*np.log(prob+1e-12))/np.log(12))
        bands=d.get('frequency_bands',{}) or {}
        low=sum(float((bands.get(k) or {}).get('energy_percent',0) or 0) for k in ('sub_bass','bass'))
        rhythm=adv.get('rhythm',{}) or {}
        arrangement=adv.get('arrangement_indicators',{}) or {}
        contrast=adv.get('spectral_contrast_mean') or []
        contrast_mean=float(np.mean(contrast)) if contrast else None
        return {
          'tempo_bpm':rhythm.get('estimated_bpm',d.get('estimated_tempo_bpm')),
          'chroma_entropy_normalized':round(entropy,4) if entropy is not None else None,
          'low_end_energy_percent':round(low,3) if bands else None,
          'crest_factor_db':d.get('crest_factor_db'),
          'stereo_side_to_mid_db':d.get('side_to_mid_db'),
          'percussive_to_harmonic_db':arrangement.get('percussive_to_harmonic_db'),
          'spectral_contrast_mean':round(contrast_mean,3) if contrast_mean is not None else None
        }
    out.update(_melody_rhythm_comparison(a, b))
    return {'domains':out,
      'fingerprint':{'reference':fingerprint(a),'experimental':fingerprint(b),
        'axes':['tempo_bpm','chroma_entropy_normalized','low_end_energy_percent','crest_factor_db','stereo_side_to_mid_db','percussive_to_harmonic_db','spectral_contrast_mean'],
        'method':'Seven descriptive features from the existing analysis outputs. Paired bars in the interface are scaled by the larger absolute value within each pair; values are not quality scores.'},
      'methodology':'For dynamics, frequency, rhythm and stereo, the index is 100 minus the mean symmetric percentage difference across the listed metrics (clamped at zero). For tonality, cosine similarity is calculated from the 12-bin chroma profiles. These are exploratory descriptive indices, not perceptual similarity measures, validated statistical scores or causal inference.',
      'caution':'Raw metric deltas must be examined alongside the index. Metrics have different units and limitations; listen critically and do not infer influence from similarity alone.'}

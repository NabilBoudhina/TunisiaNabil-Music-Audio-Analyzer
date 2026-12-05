"""Align researcher-labelled musical sections and section audio descriptors with retention curves.

All section boundaries and acoustic descriptors are user supplied. This module
performs temporal alignment and descriptive statistics; it does not detect
musical structure or infer causal effects on audience behaviour.
"""
from __future__ import annotations
import csv, io, math, statistics
from typing import Any

ALIASES = {
    'video_id': {'video_id','video id','video','معرف الفيديو'},
    'section_label': {'section_label','section label','segment label','music section','section','القسم الموسيقي','المقطع'},
    'start_seconds': {'start_seconds','start seconds','start time seconds','start time','البداية بالثواني'},
    'end_seconds': {'end_seconds','end seconds','end time seconds','end time','النهاية بالثواني'},
    'sample_type': {'sample_type','sample type','curve type'},
    'mean_lufs': {'mean_lufs','integrated lufs','lufs','mean lufs'},
    'rms_dbfs': {'rms_dbfs','rms dbfs','rms'},
    'spectral_centroid_hz': {'spectral_centroid_hz','spectral centroid hz','spectral centroid','centroid'},
    'tempo_bpm': {'tempo_bpm','tempo bpm','bpm','tempo'},
    'energy': {'energy','normalized energy','energy score'},
}
NUMERIC = ('mean_lufs','rms_dbfs','spectral_centroid_hz','tempo_bpm','energy')

def _number(value: Any, field: str, required: bool=False) -> float | None:
    if value is None or str(value).strip()=='':
        if required: raise ValueError(f'{field} is required')
        return None
    try: n=float(str(value).strip().replace(',',''))
    except ValueError: raise ValueError(f'Invalid numeric value for {field}: {value}')
    if not math.isfinite(n): raise ValueError(f'{field} must be finite')
    return n

def parse_music_sections_csv(content: str) -> list[dict[str, Any]]:
    reader=csv.DictReader(io.StringIO(content.lstrip('\ufeff')))
    if not reader.fieldnames: raise ValueError('CSV header row is missing')
    mapped={}
    for h in reader.fieldnames:
        key=str(h).strip().lower()
        for field, aliases in ALIASES.items():
            if key in aliases: mapped[field]=h; break
    missing={'video_id','section_label','start_seconds','end_seconds'}-set(mapped)
    if missing: raise ValueError('CSV is missing required columns: '+', '.join(sorted(missing)))
    from .youtube_analytics import normalize_video_id
    rows=[]
    for line, raw in enumerate(reader,start=2):
        if not any(str(v or '').strip() for v in raw.values()): continue
        try:
            vid=normalize_video_id(str(raw.get(mapped['video_id']) or ''))
            label=str(raw.get(mapped['section_label']) or '').strip()[:120]
            if not label: raise ValueError('section_label is required')
            start=_number(raw.get(mapped['start_seconds']),'start_seconds',True)
            end=_number(raw.get(mapped['end_seconds']),'end_seconds',True)
            if start < 0 or end <= start: raise ValueError('section boundaries must satisfy 0 <= start_seconds < end_seconds')
            item={'video_id':vid,'section_label':label,'start_seconds':start,'end_seconds':end,
                  'sample_type':str(raw.get(mapped['sample_type']) or '').strip()[:80] if 'sample_type' in mapped else ''}
            for field in NUMERIC: item[field]=_number(raw.get(mapped[field]),field) if field in mapped else None
            rows.append(item)
        except ValueError as exc: raise ValueError(f'CSV row {line}: {exc}')
    if not rows: raise ValueError('CSV contains no musical sections')
    rows.sort(key=lambda x:(x['video_id'],x['sample_type'],x['start_seconds']))
    for a,b in zip(rows,rows[1:]):
        if (a['video_id'],a['sample_type'])==(b['video_id'],b['sample_type']) and b['start_seconds'] < a['end_seconds']:
            raise ValueError(f'Overlapping musical sections for video {a["video_id"]}: {a["section_label"]} and {b["section_label"]}')
    return rows

def _interpolate(times: list[float], vals: list[float], t: float) -> float | None:
    if t < times[0] or t > times[-1]: return None
    for i,(a,b) in enumerate(zip(times,times[1:])):
        if a <= t <= b:
            if b==a: return vals[i]
            ratio=(t-a)/(b-a)
            return vals[i]+ratio*(vals[i+1]-vals[i])
    return vals[-1] if t==times[-1] else None

def _pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs)<3 or len(xs)!=len(ys): return None
    mx=statistics.mean(xs); my=statistics.mean(ys)
    dx=[x-mx for x in xs]; dy=[y-my for y in ys]
    denom=math.sqrt(sum(x*x for x in dx)*sum(y*y for y in dy))
    return sum(x*y for x,y in zip(dx,dy))/denom if denom else None

def analyze_structure_retention(curve_rows: list[dict[str, Any]], sections: list[dict[str, Any]]) -> dict[str, Any]:
    if len(curve_rows)<2: raise ValueError('At least two retention points are required')
    ordered=sorted(curve_rows,key=lambda x:float(x['video_time_seconds']))
    times=[float(x['video_time_seconds']) for x in ordered]
    vals=[float(x['retention_pct']) for x in ordered]
    if any(b<=a for a,b in zip(times,times[1:])): raise ValueError('Retention point times must be unique and increasing')
    aligned=[]
    for sec in sorted(sections,key=lambda x:x['start_seconds']):
        start=float(sec['start_seconds']); end=float(sec['end_seconds'])
        if start<times[0] or end>times[-1]:
            aligned.append({'section_label':sec['section_label'],'start_seconds':start,'end_seconds':end,'status':'outside_curve_coverage','retention_points':0})
            continue
        inside=[(t,v) for t,v in zip(times,vals) if start<=t<=end]
        boundary=[(start,_interpolate(times,vals,start)),*inside,(end,_interpolate(times,vals,end))]
        dedup={t:v for t,v in boundary if v is not None}
        bt=sorted(dedup); bv=[dedup[t] for t in bt]
        area=sum((bv[i]+bv[i+1])/2*(bt[i+1]-bt[i]) for i in range(len(bt)-1))
        duration=end-start
        mean=area/duration if duration>0 else None
        start_r=_interpolate(times,vals,start); end_r=_interpolate(times,vals,end)
        item={'section_label':sec['section_label'],'start_seconds':start,'end_seconds':end,'duration_seconds':duration,
              'status':'aligned','retention_points':len(inside),'start_retention_pct':start_r,'end_retention_pct':end_r,
              'mean_retention_pct':mean,'retention_change_pp':end_r-start_r if start_r is not None and end_r is not None else None}
        for f in NUMERIC: item[f]=sec.get(f)
        aligned.append(item)
    usable=[x for x in aligned if x.get('status')=='aligned']
    correlations={}
    for feature in NUMERIC:
        pairs=[(x[feature],x['mean_retention_pct']) for x in usable if x.get(feature) is not None and x.get('mean_retention_pct') is not None]
        correlations[feature]={'pearson_r':_pearson([p[0] for p in pairs],[p[1] for p in pairs]),'paired_sections':len(pairs),
          'status':('descriptive_only' if _pearson([p[0] for p in pairs],[p[1] for p in pairs]) is not None else 'insufficient_variation') if len(pairs)>=3 else 'insufficient_pairs'}
    return {'section_count':len(sections),'aligned_section_count':len(usable),
      'outside_coverage_count':sum(x.get('status')!='aligned' for x in aligned),'sections':aligned,
      'feature_retention_correlations':correlations,
      'method_notes':[
        'Musical section labels and boundaries are researcher supplied; the software does not automatically detect song structure.',
        'Retention within each section is estimated by trapezoidal integration of the supplied curve, with linear interpolation at section boundaries.',
        'Section-level acoustic descriptors are optional researcher-supplied measurements; no audio features are inferred from section names.',
        'Pearson correlations use matched sections and are descriptive only. With few sections they are unstable and do not establish causation.',
        'Sections outside the supplied retention-curve time coverage are excluded from aligned statistics and listed explicitly.',
        'Compare only curves and section features with compatible definitions, sampling, recording and reporting windows.' ]}

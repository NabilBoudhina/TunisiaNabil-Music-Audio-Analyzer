"""Audience-retention curve ingestion and descriptive analysis.

Input is a researcher-prepared CSV transcribed/exported from a permitted
YouTube Studio audience-retention view. The module never fabricates points
or infers exact viewer actions from curve movements.
"""
from __future__ import annotations
import csv, io, math, re, statistics
from typing import Any

ALIASES = {
    'video_id': {'video_id','video id','video','معرف الفيديو'},
    'video_time_seconds': {'video_time_seconds','video time seconds','elapsed time','video time','time','الزمن بالثواني'},
    'retention_pct': {'retention_pct','audience retention (%)','audience retention','retention','نسبة الاحتفاظ'},
    'segment_label': {'segment_label','segment label','music section','section','مقطع موسيقي','القسم'},
    'relative_retention_pct': {'relative_retention_pct','relative retention (%)','relative retention'},
    'sample_type': {'sample_type','sample type','curve type'},
}

def _time_seconds(value: Any) -> float:
    raw=str(value or '').strip()
    if not raw: raise ValueError('video_time_seconds is required')
    if re.fullmatch(r'\d+(?:\.\d+)?', raw):
        result=float(raw)
    elif re.fullmatch(r'\d{1,3}:\d{1,2}(?::\d{1,2})?', raw):
        p=[float(x) for x in raw.split(':')]
        result=p[0]*60+p[1] if len(p)==2 else p[0]*3600+p[1]*60+p[2]
    else: raise ValueError('video_time_seconds must be seconds, MM:SS or HH:MM:SS')
    if not math.isfinite(result) or result<0: raise ValueError('video_time_seconds must be finite and non-negative')
    return result

def _pct(value: Any, field: str) -> float | None:
    if value is None or str(value).strip()=='': return None
    raw=str(value).strip().replace('%','').replace(',','')
    try: n=float(raw)
    except ValueError: raise ValueError(f'Invalid numeric value for {field}: {value}')
    if not math.isfinite(n) or n<0 or n>100: raise ValueError(f'{field} must be between 0 and 100')
    return n

def parse_retention_csv(content: str) -> list[dict[str, Any]]:
    reader=csv.DictReader(io.StringIO(content.lstrip('\ufeff')))
    if not reader.fieldnames: raise ValueError('CSV header row is missing')
    mapped={}
    for h in reader.fieldnames:
        key=str(h).strip().lower()
        for field, aliases in ALIASES.items():
            if key in aliases: mapped[field]=h; break
    missing={'video_id','video_time_seconds','retention_pct'}-set(mapped)
    if missing: raise ValueError('CSV is missing required columns: '+', '.join(sorted(missing)))
    rows=[]
    from .youtube_analytics import normalize_video_id
    for line, raw in enumerate(reader,start=2):
        if not any(str(v or '').strip() for v in raw.values()): continue
        try:
            vid=normalize_video_id(str(raw.get(mapped['video_id']) or ''))
            t=_time_seconds(raw.get(mapped['video_time_seconds']))
            r=_pct(raw.get(mapped['retention_pct']),'retention_pct')
            if r is None: raise ValueError('retention_pct is required')
            rel=_pct(raw.get(mapped['relative_retention_pct']),'relative_retention_pct') if 'relative_retention_pct' in mapped else None
            label=str(raw.get(mapped['segment_label']) or '').strip()[:120] if 'segment_label' in mapped else ''
            sample=str(raw.get(mapped['sample_type']) or '').strip()[:80] if 'sample_type' in mapped else ''
            rows.append({'video_id':vid,'video_time_seconds':t,'retention_pct':r,'relative_retention_pct':rel,'segment_label':label,'sample_type':sample})
        except ValueError as exc: raise ValueError(f'CSV row {line}: {exc}')
    if not rows: raise ValueError('CSV contains no retention points')
    keys=[(x['video_id'],x['video_time_seconds'],x['sample_type']) for x in rows]
    if len(keys)!=len(set(keys)): raise ValueError('CSV contains duplicate video/time/sample_type points')
    by_video={}
    for x in rows: by_video.setdefault((x['video_id'],x['sample_type']),[]).append(x)
    for key, points in by_video.items():
        points.sort(key=lambda x:x['video_time_seconds'])
        if len(points)<2: raise ValueError(f'Video {key[0]} requires at least two retention points')
    return sorted(rows,key=lambda x:(x['video_id'],x['sample_type'],x['video_time_seconds']))

def analyze_retention_points(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if len(rows)<2: raise ValueError('At least two retention points are required')
    ordered=sorted(rows,key=lambda x:x['video_time_seconds'])
    times=[float(x['video_time_seconds']) for x in ordered]
    vals=[float(x['retention_pct']) for x in ordered]
    if any(b<=a for a,b in zip(times,times[1:])): raise ValueError('Retention point times must be unique and increasing')
    deltas=[]; drops=[]; rises=[]
    for a,b,ta,tb in zip(vals,vals[1:],times,times[1:]):
        d=b-a; deltas.append(d)
        event={'from_seconds':ta,'to_seconds':tb,'change_pp':d,'interval_seconds':tb-ta}
        if d<=-5: drops.append(event)
        if d>=5: rises.append(event)
    duration=times[-1]-times[0]
    area=sum((vals[i]+vals[i+1])/2*(times[i+1]-times[i]) for i in range(len(vals)-1))
    time_weighted_mean=area/duration if duration>0 else statistics.mean(vals)
    labels={}
    for x in ordered:
        label=x.get('segment_label') or 'Unlabelled'
        labels.setdefault(label,[]).append(float(x['retention_pct']))
    segment_summary=[{'segment_label':k,'points':len(v),'mean_retention_pct':statistics.mean(v),'min_retention_pct':min(v),'max_retention_pct':max(v)} for k,v in sorted(labels.items())]
    # Least-squares slope in percentage points per minute.
    xm=statistics.mean(times); ym=statistics.mean(vals)
    denom=sum((t-xm)**2 for t in times)
    slope_sec=sum((t-xm)*(v-ym) for t,v in zip(times,vals))/denom if denom else 0.0
    return {
      'point_count':len(ordered),'start_time_seconds':times[0],'end_time_seconds':times[-1],
      'duration_covered_seconds':duration,'start_retention_pct':vals[0],'end_retention_pct':vals[-1],
      'net_change_pp':vals[-1]-vals[0],'mean_retention_pct':statistics.mean(vals),
      'time_weighted_mean_retention_pct':time_weighted_mean,'median_retention_pct':statistics.median(vals),
      'minimum_retention_pct':min(vals),'maximum_retention_pct':max(vals),
      'slope_pp_per_minute':slope_sec*60,'large_drop_events':drops,'large_rise_events':rises,
      'segment_summary':segment_summary,
      'points':[{'video_time_seconds':times[i],'retention_pct':vals[i],'relative_retention_pct':ordered[i].get('relative_retention_pct'),'segment_label':ordered[i].get('segment_label') or ''} for i in range(len(ordered))],
      'method_notes':[
        'This is a descriptive analysis of the supplied curve points, not viewer-level event data.',
        'A local upward movement can be consistent with replay/rewatch interest, but it does not prove replay behaviour or identify why the curve rose.',
        'Large drop/rise events use a descriptive threshold of 5 percentage points between adjacent supplied samples; this is not a YouTube-defined threshold.',
        'Segment summaries use researcher-supplied segment labels and the points assigned to them; they are not automatic music-structure detection.',
        'Compare curves only when video duration, content type, date range, retention metric definition and sampling method are compatible.' ]}

def summarize_retention(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups={}
    for x in rows: groups.setdefault((x['video_id'],x.get('sample_type') or ''),[]).append(x)
    return [{'video_id':vid,'sample_type':sample,'analysis':analyze_retention_points(points)} for (vid,sample),points in sorted(groups.items())]

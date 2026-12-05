"""YouTube Studio snapshot ingestion and descriptive audio/performance association.

Values are researcher-supplied exports/snapshots. The module does not call the
YouTube API, infer missing metrics, or make causal claims.
"""
from __future__ import annotations
import csv, io, math, re
from datetime import date, datetime
from typing import Any

ALIASES = {
    'video_id': {'video_id','video id','video url','url','معرف الفيديو'},
    'video_title': {'video_title','video title','title','عنوان الفيديو'},
    'snapshot_date': {'snapshot_date','date','day','التاريخ'},
    'benchmark_track_id': {'benchmark_track_id','track_id','track id','معرف الأغنية'},
    'views': {'views','المشاهدات'},
    'impressions': {'impressions','مرات الظهور'},
    'impressions_ctr_pct': {'impressions_ctr_pct','impressions click-through rate (%)','impressions click through rate (%)','ctr (%)','ctr','نسبة النقر إلى مرات الظهور'},
    'watch_time_hours': {'watch_time_hours','watch time (hours)','watch time hours','وقت المشاهدة (ساعات)'},
    'average_view_duration_seconds': {'average_view_duration_seconds','average view duration','average view duration (seconds)','متوسط مدة المشاهدة'},
    'average_percentage_viewed': {'average_percentage_viewed','average percentage viewed (%)','average percentage viewed','متوسط النسبة المئوية للمشاهدة'},
    'likes': {'likes','الإعجابات'}, 'comments': {'comments','التعليقات'}, 'shares': {'shares','المشاركات'},
    'subscribers_gained': {'subscribers_gained','subscribers gained','المشتركون المكتسبون'},
}
NUMERIC = ('views','impressions','impressions_ctr_pct','watch_time_hours','average_view_duration_seconds','average_percentage_viewed','likes','comments','shares','subscribers_gained')

def _number(value: Any, field: str):
    if value is None or str(value).strip() == '': return None
    raw = str(value).strip()
    if field == 'average_view_duration_seconds' and re.fullmatch(r'\d{1,3}:\d{1,2}(?::\d{1,2})?', raw):
        parts=[int(x) for x in raw.split(':')]
        if len(parts)==2: return float(parts[0]*60+parts[1])
        return float(parts[0]*3600+parts[1]*60+parts[2])
    raw = raw.replace(',','').replace('٬','')
    pct = raw.endswith('%')
    if pct: raw = raw[:-1].strip()
    try: number = float(raw)
    except ValueError: raise ValueError(f"Invalid numeric value for {field}: {value}")
    if not math.isfinite(number) or number < 0: raise ValueError(f"{field} must be a finite non-negative number")
    if field in ('impressions_ctr_pct','average_percentage_viewed') and not pct and number <= 1:
        number *= 100
    if field in ('impressions_ctr_pct','average_percentage_viewed') and number > 100:
        raise ValueError(f"{field} cannot exceed 100 percent")
    return number

def normalize_video_id(value: str) -> str:
    value = (value or '').strip()
    if not value: raise ValueError('video_id is required')
    match = re.search(r'(?:youtu\.be/|youtube\.com/(?:watch\?v=|shorts/|embed/))([A-Za-z0-9_-]{6,})', value)
    if match: value = match.group(1)
    if not re.fullmatch(r'[A-Za-z0-9_-]{6,64}', value): raise ValueError('video_id must be a YouTube video ID or supported URL')
    return value

def normalize_snapshot(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    out['video_id'] = normalize_video_id(str(out.get('video_id') or ''))
    day = str(out.get('snapshot_date') or '').strip()
    parsed_day=None
    for fmt in ('%Y-%m-%d','%b %d, %Y','%B %d, %Y','%d %b %Y','%m/%d/%Y'):
        try: parsed_day=datetime.strptime(day[:32],fmt).date(); break
        except ValueError: pass
    if parsed_day is None: raise ValueError('snapshot_date must be ISO YYYY-MM-DD or a recognized YouTube Studio date')
    out['snapshot_date'] = parsed_day.isoformat()
    title = str(out.get('video_title') or '').strip()
    out['video_title'] = title[:500]
    track = out.get('benchmark_track_id')
    if track in ('', None): out['benchmark_track_id'] = None
    else:
        try: out['benchmark_track_id'] = int(track)
        except (TypeError, ValueError): raise ValueError('benchmark_track_id must be an integer')
        if out['benchmark_track_id'] <= 0: raise ValueError('benchmark_track_id must be positive')
    for field in NUMERIC: out[field] = _number(out.get(field), field)
    if out.get('impressions') is not None and out.get('impressions_ctr_pct') is not None and out['impressions'] == 0 and out['impressions_ctr_pct'] > 0:
        raise ValueError('CTR cannot be positive when impressions are zero')
    return out

def parse_youtube_csv(content: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(content.lstrip('\ufeff')))
    if not reader.fieldnames: raise ValueError('CSV header row is missing')
    mapped = {}
    for header in reader.fieldnames:
        key = str(header).strip().lower()
        for field, aliases in ALIASES.items():
            if key in aliases: mapped[field] = header; break
    if 'video_id' not in mapped or 'snapshot_date' not in mapped:
        raise ValueError('CSV must contain Video ID (or URL) and Date/Snapshot Date columns')
    rows=[]
    for line, raw in enumerate(reader, start=2):
        if not any(str(v or '').strip() for v in raw.values()): continue
        item={field: raw.get(header) for field,header in mapped.items()}
        try: rows.append(normalize_snapshot(item))
        except ValueError as exc: raise ValueError(f'CSV row {line}: {exc}')
    if not rows: raise ValueError('CSV contains no data rows')
    return rows

def pearson(x: list[float], y: list[float]):
    if len(x) < 3 or len(x) != len(y): return None
    mx=sum(x)/len(x); my=sum(y)/len(y)
    dx=[v-mx for v in x]; dy=[v-my for v in y]
    denom=math.sqrt(sum(v*v for v in dx)*sum(v*v for v in dy))
    return sum(a*b for a,b in zip(dx,dy))/denom if denom else None

"""Traffic-source-level YouTube performance and paid-vs-nonpaid comparison.

The module ingests researcher-supplied YouTube Studio traffic-source exports.
It does not infer organic traffic from aggregate video totals. Only explicitly
classified traffic-source rows are grouped as advertising, non-ad, or unknown.
"""
from __future__ import annotations
import csv, io, math, re
from datetime import datetime
from typing import Any

ALIASES = {
    'video_id': {'video_id','video id','content','video','معرف الفيديو'},
    'report_date': {'date','day','report_date','التاريخ'},
    'traffic_source': {'traffic source','traffic_source','traffic source type','source','مصدر الزيارات'},
    'views': {'views','views (organic)','المشاهدات'},
    'watch_time_hours': {'watch time (hours)','watch_time_hours','watch time hours','وقت المشاهدة (ساعات)'},
    'average_view_duration_seconds': {'average view duration','average view duration (seconds)','average_view_duration_seconds','متوسط مدة المشاهدة'},
    'subscribers_gained': {'subscribers gained','subscribers_gained','المشتركون المكتسبون'},
    'impressions': {'impressions','مرات الظهور'},
    'impressions_ctr_pct': {'impressions click-through rate (%)','impressions ctr (%)','impressions_ctr_pct','نسبة النقر إلى مرات الظهور'},
}
NUMERIC = ('views','watch_time_hours','average_view_duration_seconds','subscribers_gained','impressions','impressions_ctr_pct')
PAID_TERMS = ('advertising','advertisement','paid','promoted','promotion','إعلانات','مدفوع')
UNKNOWN_TERMS = ('unknown','غير معروف','غير محدد')
YOUTUBE_ORGANIC_TERMS = ('youtube search','browse features','suggested videos','channel pages','playlists','shorts feed','notifications','end screens','cards','subscriptions','subscription feed','sound pages','hashtag pages','related videos','youtube home','youtube browse','بحث youtube','الفيديوهات المقترحة')

def _num(v: Any, field: str):
    if v is None or str(v).strip() == '': return None
    raw=str(v).strip().replace(',','').replace('٬','')
    if field=='average_view_duration_seconds' and re.fullmatch(r'\d{1,3}:\d{1,2}(?::\d{1,2})?',raw):
        p=[int(x) for x in raw.split(':')]
        return float(p[0]*60+p[1]) if len(p)==2 else float(p[0]*3600+p[1]*60+p[2])
    pct=raw.endswith('%')
    if pct: raw=raw[:-1].strip()
    try: n=float(raw)
    except ValueError: raise ValueError(f'Invalid numeric value for {field}: {v}')
    if not math.isfinite(n) or n<0: raise ValueError(f'{field} must be finite and non-negative')
    if field=='impressions_ctr_pct':
        if not pct and n<=1: n*=100
        if n>100: raise ValueError('impressions_ctr_pct cannot exceed 100 percent')
    return n

def classify_traffic_source(source: str) -> str:
    s=(source or '').strip().lower()
    if not s or any(x in s for x in UNKNOWN_TERMS): return 'unknown'
    if any(x in s for x in PAID_TERMS): return 'paid_advertising'
    if any(x in s for x in YOUTUBE_ORGANIC_TERMS): return 'organic_youtube'
    return 'non_paid_other'

def normalize_traffic_row(row: dict[str, Any]) -> dict[str, Any]:
    out=dict(row)
    from .youtube_analytics import normalize_video_id
    out['video_id']=normalize_video_id(str(out.get('video_id') or ''))
    day=str(out.get('report_date') or '').strip()
    parsed=None
    for fmt in ('%Y-%m-%d','%b %d, %Y','%B %d, %Y','%d %b %Y','%m/%d/%Y'):
        try: parsed=datetime.strptime(day[:32],fmt).date(); break
        except ValueError: pass
    if parsed is None: raise ValueError('report_date must use a recognized date format')
    out['report_date']=parsed.isoformat()
    out['traffic_source']=str(out.get('traffic_source') or '').strip()[:160]
    if not out['traffic_source']: raise ValueError('traffic_source is required')
    out['traffic_class']=classify_traffic_source(out['traffic_source'])
    for f in NUMERIC: out[f]=_num(out.get(f),f)
    return out

def parse_traffic_csv(content: str) -> list[dict[str, Any]]:
    reader=csv.DictReader(io.StringIO(content.lstrip('\ufeff')))
    if not reader.fieldnames: raise ValueError('CSV header row is missing')
    mapped={}
    for h in reader.fieldnames:
        key=str(h).strip().lower()
        for field,aliases in ALIASES.items():
            if key in aliases: mapped[field]=h; break
    required={'video_id','report_date','traffic_source','views'}
    missing=required-set(mapped)
    if missing: raise ValueError('CSV is missing required columns: '+', '.join(sorted(missing)))
    rows=[]
    for line,raw in enumerate(reader,start=2):
        if not any(str(v or '').strip() for v in raw.values()): continue
        try: rows.append(normalize_traffic_row({f:raw.get(h) for f,h in mapped.items()}))
        except ValueError as exc: raise ValueError(f'CSV row {line}: {exc}')
    if not rows: raise ValueError('CSV contains no traffic-source rows')
    keys=[(r['video_id'],r['report_date'],r['traffic_source']) for r in rows]
    if len(keys)!=len(set(keys)): raise ValueError('CSV contains duplicate video/date/traffic_source rows')
    return rows

def summarize_sources(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups={k:[] for k in ('paid_advertising','organic_youtube','non_paid_other','unknown')}
    for r in rows: groups[r['traffic_class']].append(r)
    out={}
    for key,items in groups.items():
        result={'rows':len(items),'views':None,'watch_time_hours':None,'subscribers_gained':None,'impressions':None,'average_view_duration_seconds':None,'traffic_sources':sorted({x['traffic_source'] for x in items})}
        for metric in ('views','watch_time_hours','subscribers_gained','impressions'):
            vals=[x[metric] for x in items if x.get(metric) is not None]
            result[metric]=sum(vals) if vals else None
        # Weighted average duration by views; only when both are present.
        pairs=[(x.get('average_view_duration_seconds'),x.get('views')) for x in items if x.get('average_view_duration_seconds') is not None and x.get('views') is not None and x.get('views')>0]
        result['average_view_duration_seconds']=sum(a*b for a,b in pairs)/sum(b for _,b in pairs) if pairs else None
        out[key]=result
    total_views=sum(x['views'] for key in ('paid_advertising','organic_youtube','non_paid_other') for x in groups[key] if x.get('views') is not None)
    paid_views=out['paid_advertising']['views']; organic_views=out['organic_youtube']['views']
    out['coverage']={'rows':len(rows),'classified_rows':len(groups['paid_advertising'])+len(groups['organic_youtube'])+len(groups['non_paid_other']),'unknown_rows':len(groups['unknown']),'classified_views':total_views}
    out['shares']={'paid_views_pct':paid_views/total_views*100 if paid_views is not None and total_views else None,'youtube_organic_views_pct':organic_views/total_views*100 if organic_views is not None and total_views else None}
    return out

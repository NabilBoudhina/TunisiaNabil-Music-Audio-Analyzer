"""Paid YouTube campaign CSV ingestion and phase comparison.

The module stores researcher-provided daily campaign exports. Currency values
are never converted or combined across currencies; campaign data remain separate
from YouTube Studio organic/overall analytics snapshots.
"""
from __future__ import annotations
import csv, io, math, re
from datetime import datetime
from typing import Any

ALIASES = {
    'campaign_id': {'campaign_id','campaign id','campaign id (google ads)','معرف الحملة'},
    'campaign_name': {'campaign_name','campaign','campaign name','اسم الحملة'},
    'video_id': {'video_id','video id','youtube video id','معرف الفيديو'},
    'report_date': {'date','day','report_date','report date','التاريخ'},
    'impressions': {'impressions','مرات الظهور'},
    'clicks': {'clicks','النقرات'},
    'cost': {'cost','cost (currency)','cost (converted currency)','التكلفة','الإنفاق'},
    'currency_code': {'currency','currency code','currency_code','رمز العملة'},
    'video_views': {'video views','views','video_views','مشاهدات الفيديو'},
    'conversions': {'conversions','التحويلات'},
}
NUMERIC=('impressions','clicks','cost','video_views','conversions')

def _num(v: Any, field: str):
    if v is None or str(v).strip()=='': return None
    raw=str(v).strip().replace(',','').replace('٬','')
    # Accept decimal comma only when no decimal point is present.
    if re.fullmatch(r'-?\d+,\d{1,2}',raw): raw=raw.replace(',','.')
    try: n=float(raw)
    except ValueError: raise ValueError(f'Invalid numeric value for {field}: {v}')
    if not math.isfinite(n) or n<0: raise ValueError(f'{field} must be finite and non-negative')
    return n

def normalize_ad_row(row: dict[str,Any]) -> dict[str,Any]:
    out=dict(row)
    cid=str(out.get('campaign_id') or '').strip()
    if not cid: raise ValueError('campaign_id is required')
    if len(cid)>128 or not re.fullmatch(r'[A-Za-z0-9_.:-]+',cid): raise ValueError('campaign_id must contain only letters, numbers, dot, underscore, colon or hyphen')
    out['campaign_id']=cid
    out['campaign_name']=str(out.get('campaign_name') or cid).strip()[:300]
    day=str(out.get('report_date') or '').strip()
    try: out['report_date']=datetime.strptime(day[:10],'%Y-%m-%d').date().isoformat()
    except ValueError: raise ValueError('report_date must use YYYY-MM-DD')
    vid=str(out.get('video_id') or '').strip()
    if vid:
        m=re.search(r'(?:youtu\.be/|youtube\.com/(?:watch\?v=|shorts/|embed/))([A-Za-z0-9_-]{6,})',vid)
        if m: vid=m.group(1)
        if not re.fullmatch(r'[A-Za-z0-9_-]{6,64}',vid): raise ValueError('video_id must be a YouTube video ID or supported URL')
    out['video_id']=vid or None
    currency=str(out.get('currency_code') or '').strip().upper()
    if out.get('cost') not in (None,'') and not re.fullmatch(r'[A-Z]{3}',currency):
        raise ValueError('currency_code (ISO 4217, e.g. TND or USD) is required when cost is supplied')
    out['currency_code']=currency or None
    for f in NUMERIC: out[f]=_num(out.get(f),f)
    if out.get('clicks') is not None and out.get('impressions') is not None and out['clicks']>out['impressions']:
        raise ValueError('clicks cannot exceed impressions')
    return out

def parse_ads_csv(content: str) -> list[dict[str,Any]]:
    reader=csv.DictReader(io.StringIO(content.lstrip('\ufeff')))
    if not reader.fieldnames: raise ValueError('CSV header row is missing')
    mapped={}
    for h in reader.fieldnames:
        key=str(h).strip().lower()
        for field,aliases in ALIASES.items():
            if key in aliases: mapped[field]=h; break
    required={'campaign_id','report_date','impressions','clicks'}
    missing=required-set(mapped)
    if missing: raise ValueError('CSV is missing required columns: '+', '.join(sorted(missing)))
    rows=[]
    for line,raw in enumerate(reader,start=2):
        if not any(str(v or '').strip() for v in raw.values()): continue
        item={f:raw.get(h) for f,h in mapped.items()}
        try: rows.append(normalize_ad_row(item))
        except ValueError as e: raise ValueError(f'CSV row {line}: {e}')
    if not rows: raise ValueError('CSV contains no data rows')
    return rows

def aggregate_phase(rows: list[dict[str,Any]], start: str, end: str) -> dict[str,Any]:
    selected=[r for r in rows if start<=r['report_date']<=end]
    # A total is only emitted when every imported row in the phase has that
    # metric. This prevents blank cells from silently becoming zero activity.
    sums={k:(sum(float(r[k]) for r in selected) if selected and all(r.get(k) is not None for r in selected) else None) for k in NUMERIC}
    currency_set={r['currency_code'] for r in selected if r.get('cost') is not None and r.get('currency_code')}
    currency=next(iter(currency_set)) if len(currency_set)==1 else None
    currency_consistent=len(currency_set)<=1
    cost=sums['cost'] if sums['cost'] is not None and currency_consistent and len(currency_set)==1 else None
    ctr=100*sums['clicks']/sums['impressions'] if sums['clicks'] is not None and sums['impressions'] not in (None,0) else None
    cpv=cost/sums['video_views'] if cost is not None and sums['video_views'] not in (None,0) else None
    cpc=cost/sums['clicks'] if cost is not None and sums['clicks'] not in (None,0) else None
    coverage={k:sum(r.get(k) is not None for r in selected) for k in NUMERIC}
    notes=[]
    if not currency_consistent: notes.append('Cost suppressed because multiple currencies occur in this phase.')
    for metric,count in coverage.items():
        if count<len(selected): notes.append(f'{metric} suppressed because it is missing in some daily rows ({count}/{len(selected)} complete).')
    return {'start_date':start,'end_date':end,'days_with_data':len({r['report_date'] for r in selected}),'rows':len(selected),
      'impressions':sums['impressions'],'clicks':sums['clicks'],'video_views':sums['video_views'],'conversions':sums['conversions'],
      'cost':cost,'currency_code':currency if cost is not None else None,'currency_consistent':currency_consistent,
      'ctr_pct':ctr,'cpv':cpv,'cpc':cpc,'metric_rows_complete':coverage,'notes':notes}

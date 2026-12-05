import io
from fastapi.testclient import TestClient
import pytest
import backend.main as main
from backend.youtube_ads import normalize_ad_row, parse_ads_csv, aggregate_phase


def test_normalize_paid_campaign_row_and_currency_requirement():
    row=normalize_ad_row({'campaign_id':'C-1','campaign_name':'Barrani promo','report_date':'2026-12-01','impressions':'1000','clicks':'25','cost':'12.5','currency_code':'TND','video_views':'300'})
    assert row['campaign_id']=='C-1' and row['cost']==12.5 and row['currency_code']=='TND'
    with pytest.raises(ValueError,match='currency_code'):
        normalize_ad_row({'campaign_id':'C-1','report_date':'2026-12-01','cost':'12'})
    with pytest.raises(ValueError,match='clicks cannot exceed'):
        normalize_ad_row({'campaign_id':'C-1','report_date':'2026-12-01','impressions':'3','clicks':'4'})


def test_parse_google_ads_csv():
    rows=parse_ads_csv('Campaign ID,Campaign,Date,Impressions,Clicks,Cost,Currency,Video views\nC1,Barrani,2026-12-01,1000,20,8.5,TND,300\n')
    assert len(rows)==1 and rows[0]['campaign_name']=='Barrani'
    assert rows[0]['impressions']==1000 and rows[0]['video_views']==300


def test_aggregate_phase_rates_are_recomputed_and_currency_guarded():
    rows=[
      {'report_date':'2026-12-01','impressions':100,'clicks':10,'cost':5,'currency_code':'TND','video_views':50,'conversions':1},
      {'report_date':'2026-12-02','impressions':300,'clicks':30,'cost':15,'currency_code':'TND','video_views':150,'conversions':3},
    ]
    p=aggregate_phase(rows,'2026-12-01','2026-12-02')
    assert p['impressions']==400 and p['clicks']==40 and p['ctr_pct']==10
    assert p['cost']==20 and p['cpv']==0.1 and p['cpc']==0.5 and p['days_with_data']==2
    rows[1]['currency_code']='USD'
    p=aggregate_phase(rows,'2026-12-01','2026-12-02')
    assert p['cost'] is None and p['cpv'] is None and not p['currency_consistent']


def test_paid_campaign_import_and_phase_report_are_separate(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'ads.sqlite3');main.init_db();client=TestClient(main.app)
    csv_text=('Campaign ID,Campaign,Video ID,Date,Impressions,Clicks,Cost,Currency,Video views,Conversions\n'
      'C1,Barrani campaign,AbCdEf12345,2026-11-28,1000,20,5,TND,200,1\n'
      'C1,Barrani campaign,AbCdEf12345,2026-11-29,1200,24,6,TND,240,1\n'
      'C1,Barrani campaign,AbCdEf12345,2026-11-30,2000,50,10,TND,700,3\n'
      'C1,Barrani campaign,AbCdEf12345,2026-12-01,2200,55,11,TND,770,4\n'
      'C1,Barrani campaign,AbCdEf12345,2026-12-02,900,18,4,TND,180,1\n')
    r=client.post('/api/youtube-ads/import-csv',files={'file':('ads.csv',csv_text,'text/csv')})
    assert r.status_code==200 and r.json()['imported']==5
    assert len(client.get('/api/youtube-ads/campaigns').json())==1
    payload={'video_id':'AbCdEf12345','phases':{
      'pre':{'start_date':'2026-11-28','end_date':'2026-11-29'},
      'during':{'start_date':'2026-11-30','end_date':'2026-12-01'},
      'post':{'start_date':'2026-12-02','end_date':'2026-12-02'}}}
    report=client.post('/api/youtube-ads/campaigns/C1/phase-report',json=payload)
    assert report.status_code==200
    d=report.json();assert d['phases']['during']['impressions']==4200
    assert d['phases']['during']['ctr_pct']==2.5
    assert len(d['comparisons'])==2
    assert client.get('/api/youtube-ads/campaigns/C1/daily.csv').status_code==200
    overlap={'phases':{'pre':{'start_date':'2026-11-28','end_date':'2026-11-30'},'during':{'start_date':'2026-11-30','end_date':'2026-12-01'}}}
    assert client.post('/api/youtube-ads/campaigns/C1/phase-report',json=overlap).status_code==400


def test_missing_metric_cells_are_not_silently_counted_as_zero():
    rows=[
      {'report_date':'2026-12-01','impressions':100,'clicks':10,'cost':5,'currency_code':'TND','video_views':50,'conversions':1},
      {'report_date':'2026-12-02','impressions':None,'clicks':None,'cost':None,'currency_code':None,'video_views':None,'conversions':None},
    ]
    phase=aggregate_phase(rows,'2026-12-01','2026-12-02')
    assert phase['impressions'] is None and phase['clicks'] is None
    assert phase['ctr_pct'] is None and phase['cost'] is None
    assert phase['metric_rows_complete']['impressions']==1
    assert any('suppressed' in note for note in phase['notes'])


def test_paid_campaign_records_do_not_create_studio_videos(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'separation.sqlite3');main.init_db();client=TestClient(main.app)
    csv_text='Campaign ID,Date,Impressions,Clicks\nC2,2026-12-01,100,5\n'
    assert client.post('/api/youtube-ads/import-csv',files={'file':('ads.csv',csv_text,'text/csv')}).status_code==200
    assert client.get('/api/youtube/videos').json()==[]

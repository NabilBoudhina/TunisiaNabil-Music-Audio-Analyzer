from fastapi.testclient import TestClient
import pytest
import backend.main as main
from backend.youtube_impact import classify_traffic_source, parse_traffic_csv, summarize_sources


def test_traffic_source_classification_keeps_unknown_separate():
    assert classify_traffic_source('YouTube advertising') == 'paid_advertising'
    assert classify_traffic_source('Promoted video') == 'paid_advertising'
    assert classify_traffic_source('YouTube Search') == 'organic_youtube'
    assert classify_traffic_source('External') == 'non_paid_other'
    assert classify_traffic_source('') == 'unknown'
    assert classify_traffic_source('Unknown') == 'unknown'
    # A valid source containing the word "other" is not silently discarded.
    assert classify_traffic_source('Other YouTube features') == 'non_paid_other'


def test_parse_traffic_source_csv_and_duration():
    rows = parse_traffic_csv(
        'Video ID,Date,Traffic source,Views,Watch time (hours),Average view duration (seconds),Subscribers gained\n'
        'AbCdEf12345,2026-12-01,YouTube advertising,100,1.5,0:54,0\n'
        'AbCdEf12345,2026-12-01,YouTube Search,250,3.2,46,2\n'
    )
    assert len(rows) == 2
    assert rows[0]['traffic_class'] == 'paid_advertising'
    assert rows[0]['average_view_duration_seconds'] == 54
    assert rows[1]['traffic_class'] == 'organic_youtube'


def test_traffic_source_csv_rejects_duplicate_source_day_video():
    with pytest.raises(ValueError, match='duplicate'):
        parse_traffic_csv(
            'Video ID,Date,Traffic source,Views\n'
            'AbCdEf12345,2026-12-01,YouTube Search,10\n'
            'AbCdEf12345,2026-12-01,YouTube Search,11\n'
        )


def test_source_summary_uses_weighted_average_duration_and_unknown_bucket():
    rows = [
        {'traffic_class':'organic_youtube','traffic_source':'Search','views':100,'watch_time_hours':1,'subscribers_gained':2,'impressions':1000,'average_view_duration_seconds':60},
        {'traffic_class':'organic_youtube','traffic_source':'Browse','views':300,'watch_time_hours':2,'subscribers_gained':1,'impressions':2000,'average_view_duration_seconds':30},
        {'traffic_class':'paid_advertising','traffic_source':'Advertising','views':50,'watch_time_hours':0.5,'subscribers_gained':0,'impressions':None,'average_view_duration_seconds':20},
        {'traffic_class':'unknown','traffic_source':'Unknown','views':5,'watch_time_hours':None,'subscribers_gained':None,'impressions':None,'average_view_duration_seconds':None},
    ]
    result = summarize_sources(rows)
    assert result['organic_youtube']['views'] == 400
    assert result['organic_youtube']['average_view_duration_seconds'] == 37.5
    assert result['paid_advertising']['views'] == 50
    assert result['unknown']['views'] == 5
    assert result['coverage']['unknown_rows'] == 1
    assert result['shares']['youtube_organic_views_pct'] == pytest.approx(400/450*100)


def test_paid_vs_nonpaid_import_report_and_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'impact.sqlite3')
    main.init_db()
    client = TestClient(main.app)
    traffic = (
        'Video ID,Date,Traffic source,Views,Watch time (hours),Average view duration (seconds),Subscribers gained\n'
        'AbCdEf12345,2026-12-01,YouTube advertising,100,1.5,54,0\n'
        'AbCdEf12345,2026-12-01,YouTube Search,250,3.2,46,2\n'
        'AbCdEf12345,2026-12-01,Browse features,150,2.0,48,1\n'
        'AbCdEf12345,2026-12-01,Unknown,5,,,\n'
    )
    r = client.post('/api/youtube-impact/import-traffic-csv', files={'file': ('traffic.csv', traffic, 'text/csv')})
    assert r.status_code == 200 and r.json()['imported'] == 4
    assert r.json()['classification_counts'] == {'paid_advertising': 1, 'organic_youtube': 2, 'non_paid_other': 0, 'unknown': 1}
    ads = ('Campaign ID,Campaign,Video ID,Date,Impressions,Clicks,Cost,Currency,Video views,Conversions\n'
           'C1,Barrani,AbCdEf12345,2026-12-01,1000,25,10,TND,100,1\n')
    assert client.post('/api/youtube-ads/import-csv', files={'file': ('ads.csv', ads, 'text/csv')}).status_code == 200
    report = client.post('/api/youtube-impact/report', json={
        'video_id':'AbCdEf12345','campaign_id':'C1','start_date':'2026-12-01','end_date':'2026-12-01'
    })
    assert report.status_code == 200
    data = report.json()
    assert data['traffic_sources']['paid_advertising']['views'] == 100
    assert data['traffic_sources']['organic_youtube']['views'] == 400
    assert data['google_ads']['video_views'] == 100
    assert data['coverage']['unknown_source_rows'] == 1
    assert client.get('/api/youtube-impact/traffic.csv?video_id=AbCdEf12345').status_code == 200
    assert client.get('/api/youtube-impact/traffic-template.csv').status_code == 200


def test_impact_report_requires_matching_video_campaign_and_date_range(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'impact_missing.sqlite3')
    main.init_db()
    client = TestClient(main.app)
    assert client.post('/api/youtube-impact/report', json={
        'video_id':'AbCdEf12345','campaign_id':'C1','start_date':'2026-12-02','end_date':'2026-12-01'
    }).status_code == 400
    assert client.post('/api/youtube-impact/report', json={
        'video_id':'AbCdEf12345','campaign_id':'C1','start_date':'2026-12-01','end_date':'2026-12-02'
    }).status_code == 404

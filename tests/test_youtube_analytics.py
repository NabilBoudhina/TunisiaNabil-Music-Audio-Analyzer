import io, json
from fastapi.testclient import TestClient
import backend.main as main
from backend.youtube_analytics import normalize_snapshot, parse_youtube_csv, pearson


def test_normalize_youtube_snapshot_and_percentages():
    item=normalize_snapshot({'video_id':'https://youtu.be/AbCdEf12345','snapshot_date':'2026-12-05','views':'1200','impressions':'10000','impressions_ctr_pct':'4.5%','average_percentage_viewed':'0.42','average_view_duration_seconds':'1:23'})
    assert item['video_id']=='AbCdEf12345'
    assert item['impressions_ctr_pct']==4.5
    assert item['average_percentage_viewed']==42
    assert item['average_view_duration_seconds']==83
    assert item['views']==1200


def test_parse_youtube_studio_csv():
    rows=parse_youtube_csv('Video ID,Date,Views,Impressions,Impressions click-through rate (%),Watch time (hours),Average view duration\nAbCdEf12345,\"Dec 5, 2026\",100,2000,5.2%,3.5,1:23\n')
    assert len(rows)==1 and rows[0]['views']==100 and rows[0]['impressions_ctr_pct']==5.2
    assert rows[0]['snapshot_date']=='2026-12-05' and rows[0]['average_view_duration_seconds']==83


def test_youtube_snapshot_api_import_and_report(tmp_path, monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'youtube.sqlite3')
    main.init_db(); client=TestClient(main.app)
    sets=client.get('/api/benchmarks').json(); tracks=sets[0]['tracks']; track=tracks[0]
    payload={'video_id':'AbCdEf12345','video_title':'Reference video','benchmark_track_id':track['id'],'snapshot_date':'2026-12-05','views':1000,'impressions':12000,'impressions_ctr_pct':4.2,'watch_time_hours':100,'average_view_duration_seconds':80,'average_percentage_viewed':35,'likes':40}
    r=client.post('/api/youtube/snapshots',json=payload)
    assert r.status_code==200 and r.json()['views']==1000
    listed=client.get('/api/youtube/videos').json()
    assert len(listed)==1 and listed[0]['benchmark_track_id']==track['id']
    report=client.get(f"/api/youtube/benchmarks/{sets[0]['benchmark_set']['id']}/report")
    assert report.status_code==200 and report.json()['summary']['videos_linked']==1
    assert client.get(f"/api/youtube/benchmarks/{sets[0]['benchmark_set']['id']}/report.csv").status_code==200
    # A second snapshot updates only its own date; latest snapshot is selected in reports.
    payload['snapshot_date']='2026-12-06';payload['views']=1100
    assert client.post('/api/youtube/snapshots',json=payload).status_code==200
    report=client.get(f"/api/youtube/benchmarks/{sets[0]['benchmark_set']['id']}/report").json()
    assert report['tracks'][0]['youtube_snapshot']['views']==1100


def test_youtube_csv_import_and_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'youtube_csv.sqlite3');main.init_db();client=TestClient(main.app)
    content='Video ID,Date,Views,Impressions,CTR (%)\nAbCdEf12345,2026-12-05,250,5000,3.4%\n'
    r=client.post('/api/youtube/import-csv',files={'file':('studio.csv',content,'text/csv')})
    assert r.status_code==200 and r.json()['imported']==1
    bad=client.post('/api/youtube/snapshots',json={'video_id':'bad','snapshot_date':'yesterday','views':-1})
    assert bad.status_code==400


def test_pearson_requires_three_nonconstant_pairs():
    assert pearson([1,2],[2,4]) is None
    assert pearson([1,2,3],[2,4,6])==1.0
    assert pearson([1,1,1],[2,3,4]) is None


def test_youtube_report_pairs_audio_metrics_and_reports_descriptive_correlation(tmp_path, monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'youtube_corr.sqlite3');main.init_db();client=TestClient(main.app)
    benchmark=client.get('/api/benchmarks').json()[0];set_id=benchmark['benchmark_set']['id']
    refs=[t for t in benchmark['tracks'] if t['role']=='reference'][:3]
    for i,track in enumerate(refs, start=1):
        with main.conn() as c:
            cur=c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',
                ('2026-12-05T00:00:00+00:00',f'audio{i}.wav',json.dumps({'integrated_lufs_ebu_r128':-10.0+i,'rms_dbfs':-12.0+i})))
            aid=cur.lastrowid
        assert client.post(f"/api/benchmark-tracks/{track['id']}/link-analysis",json={'analysis_id':aid}).status_code==200
        assert client.post('/api/youtube/snapshots',json={'video_id':f'VideoID{i}abc','benchmark_track_id':track['id'],'snapshot_date':'2026-12-05','views':i*1000,'watch_time_hours':i*10,'impressions_ctr_pct':i*2}).status_code==200
    report=client.get(f'/api/youtube/benchmarks/{set_id}/report').json()
    item=next(x for x in report['associations'] if x['audio_metric']=='integrated_lufs_ebu_r128' and x['youtube_metric']=='views')
    assert item['n']==3 and item['pearson_r']>0.999
    assert item['status']=='descriptive_association_only'

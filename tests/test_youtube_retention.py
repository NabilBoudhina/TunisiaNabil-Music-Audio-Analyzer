from fastapi.testclient import TestClient
import pytest
import backend.main as main
from backend.youtube_retention import parse_retention_csv, analyze_retention_points


def test_parse_retention_csv_time_formats_and_segments():
    rows=parse_retention_csv(
        'Video ID,Video time seconds,Audience retention (%),Relative retention (%),Segment label,Sample type\n'
        'AbCdEf12345,0,100,100,Intro,absolute\n'
        'AbCdEf12345,00:30,72,80,Verse,absolute\n'
        'AbCdEf12345,1:00,78,85,Chorus,absolute\n'
    )
    assert [x['video_time_seconds'] for x in rows] == [0,30,60]
    assert rows[1]['retention_pct'] == 72
    assert rows[2]['segment_label'] == 'Chorus'


def test_retention_parser_rejects_missing_or_out_of_range_values():
    with pytest.raises(ValueError, match='retention_pct is required'):
        parse_retention_csv('Video ID,Video time seconds,Audience retention (%)\nAbCdEf12345,0,\nAbCdEf12345,1,50\n')
    with pytest.raises(ValueError, match='between 0 and 100'):
        parse_retention_csv('Video ID,Video time seconds,Audience retention (%)\nAbCdEf12345,0,110\nAbCdEf12345,1,50\n')


def test_retention_parser_rejects_duplicate_points_and_singletons():
    with pytest.raises(ValueError, match='duplicate'):
        parse_retention_csv('Video ID,Video time seconds,Audience retention (%)\nAbCdEf12345,0,100\nAbCdEf12345,0,99\n')
    with pytest.raises(ValueError, match='at least two'):
        parse_retention_csv('Video ID,Video time seconds,Audience retention (%)\nAbCdEf12345,0,100\n')


def test_retention_analysis_metrics_and_event_thresholds():
    rows=[
        {'video_time_seconds':0,'retention_pct':100,'segment_label':'Intro'},
        {'video_time_seconds':30,'retention_pct':80,'segment_label':'Verse'},
        {'video_time_seconds':60,'retention_pct':88,'segment_label':'Chorus'},
        {'video_time_seconds':90,'retention_pct':50,'segment_label':'Bridge'},
    ]
    result=analyze_retention_points(rows)
    assert result['point_count']==4
    assert result['net_change_pp']==-50
    assert result['large_drop_events'][0]['change_pp']==-20
    assert result['large_rise_events'][0]['change_pp']==8
    assert len(result['segment_summary'])==4
    assert result['time_weighted_mean_retention_pct'] > 0


def test_retention_api_import_report_and_export(tmp_path, monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'retention.sqlite3')
    main.init_db(); client=TestClient(main.app)
    csv_data=('Video ID,Video time seconds,Audience retention (%),Segment label,Sample type\n'
              'AbCdEf12345,0,100,Intro,absolute\n'
              'AbCdEf12345,30,75,Verse,absolute\n'
              'AbCdEf12345,60,82,Chorus,absolute\n')
    imported=client.post('/api/youtube-retention/import-csv',files={'file':('retention.csv',csv_data,'text/csv')})
    assert imported.status_code==200 and imported.json()['imported']==3
    assert client.get('/api/youtube-retention/videos').json()[0]['point_count']==3
    report=client.get('/api/youtube-retention/report?video_id=AbCdEf12345&sample_type=absolute')
    assert report.status_code==200
    assert report.json()['analysis']['end_retention_pct']==82
    assert client.get('/api/youtube-retention/points.csv?video_id=AbCdEf12345&sample_type=absolute').status_code==200
    assert client.get('/api/youtube-retention/template.csv').status_code==200


def test_retention_api_rejects_bad_file_and_missing_report(tmp_path, monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'retention_missing.sqlite3')
    main.init_db(); client=TestClient(main.app)
    bad=client.post('/api/youtube-retention/import-csv',files={'file':('bad.csv','Video ID,Video time seconds\nAbCdEf12345,0\n','text/csv')})
    assert bad.status_code==400
    assert client.get('/api/youtube-retention/report?video_id=AbCdEf12345').status_code==404

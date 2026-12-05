from fastapi.testclient import TestClient
import pytest
import backend.main as main
from backend.youtube_structure_retention import parse_music_sections_csv, analyze_structure_retention


def test_parse_music_sections_and_optional_features():
    rows=parse_music_sections_csv(
        'Video ID,Section label,Start seconds,End seconds,Sample type,Mean LUFS,RMS dBFS,Spectral Centroid Hz,Tempo BPM,Energy\n'
        'AbCdEf12345,Intro,0,20,absolute,-14,-18,1800,90,0.3\n'
        'AbCdEf12345,Chorus,20,50,absolute,-10,-13,2600,120,0.8\n'
    )
    assert len(rows)==2
    assert rows[1]['section_label']=='Chorus'
    assert rows[0]['mean_lufs']==-14
    assert rows[1]['energy']==0.8


def test_parser_rejects_bad_boundaries_and_overlaps():
    with pytest.raises(ValueError,match='boundaries'):
        parse_music_sections_csv('Video ID,Section label,Start seconds,End seconds\nAbCdEf12345,Intro,10,10\n')
    with pytest.raises(ValueError,match='Overlapping'):
        parse_music_sections_csv('Video ID,Section label,Start seconds,End seconds\nAbCdEf12345,Intro,0,20\nAbCdEf12345,Verse,19,30\n')


def test_align_sections_with_curve_and_correlate_features():
    curve=[{'video_time_seconds':0,'retention_pct':100},{'video_time_seconds':10,'retention_pct':90},
           {'video_time_seconds':20,'retention_pct':80},{'video_time_seconds':30,'retention_pct':70},
           {'video_time_seconds':40,'retention_pct':60},{'video_time_seconds':50,'retention_pct':50}]
    sections=[
      {'section_label':'Intro','start_seconds':0,'end_seconds':10,'mean_lufs':-16,'rms_dbfs':-20,'spectral_centroid_hz':1000,'tempo_bpm':80,'energy':0.2},
      {'section_label':'Verse','start_seconds':10,'end_seconds':30,'mean_lufs':-13,'rms_dbfs':-16,'spectral_centroid_hz':1800,'tempo_bpm':100,'energy':0.5},
      {'section_label':'Chorus','start_seconds':30,'end_seconds':50,'mean_lufs':-9,'rms_dbfs':-12,'spectral_centroid_hz':2600,'tempo_bpm':120,'energy':0.9},
      {'section_label':'Outro','start_seconds':50,'end_seconds':60,'mean_lufs':-12,'rms_dbfs':-15,'spectral_centroid_hz':2000,'tempo_bpm':90,'energy':0.4},
    ]
    result=analyze_structure_retention(curve,sections)
    assert result['aligned_section_count']==3
    assert result['outside_coverage_count']==1
    assert result['sections'][0]['mean_retention_pct']==pytest.approx(95)
    assert result['sections'][1]['mean_retention_pct']==pytest.approx(80)
    assert result['feature_retention_correlations']['energy']['paired_sections']==3
    assert result['feature_retention_correlations']['energy']['pearson_r'] is not None


def test_structure_retention_api_workflow(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'structure.sqlite3')
    main.init_db(); client=TestClient(main.app)
    retention=('Video ID,Video time seconds,Audience retention (%),Sample type\n'
      'AbCdEf12345,0,100,absolute\nAbCdEf12345,10,90,absolute\nAbCdEf12345,20,80,absolute\nAbCdEf12345,30,70,absolute\n')
    sections=('Video ID,Section label,Start seconds,End seconds,Sample type,Mean LUFS\n'
      'AbCdEf12345,Intro,0,10,absolute,-15\nAbCdEf12345,Chorus,10,30,absolute,-10\n')
    assert client.post('/api/youtube-retention/import-csv',files={'file':('r.csv',retention,'text/csv')}).status_code==200
    imported=client.post('/api/youtube-structure-retention/import-csv',files={'file':('s.csv',sections,'text/csv')})
    assert imported.status_code==200 and imported.json()['imported']==2
    report=client.get('/api/youtube-structure-retention/report?video_id=AbCdEf12345&sample_type=absolute')
    assert report.status_code==200
    assert report.json()['analysis']['aligned_section_count']==2
    assert client.get('/api/youtube-structure-retention/sections.csv?video_id=AbCdEf12345&sample_type=absolute').status_code==200
    assert client.get('/api/youtube-structure-retention/template.csv').status_code==200


def test_structure_retention_api_missing_inputs(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'structure_missing.sqlite3')
    main.init_db(); client=TestClient(main.app)
    assert client.get('/api/youtube-structure-retention/report?video_id=AbCdEf12345').status_code==404
    bad=client.post('/api/youtube-structure-retention/import-csv',files={'file':('bad.csv','Video ID,Start seconds\nAbCdEf12345,0\n','text/csv')})
    assert bad.status_code==400

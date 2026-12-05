import json
from fastapi.testclient import TestClient
import backend.main as main


def test_readiness_reports_missing_reference_and_metadata_without_claiming_certification(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'readiness.sqlite3')
    main.init_db()
    set_id = TestClient(main.app).get('/api/benchmarks').json()[0]['benchmark_set']['id']
    client = TestClient(main.app)
    response = client.get(f'/api/benchmarks/{set_id}/readiness')
    assert response.status_code == 200
    data = response.json()
    assert data['overall_status'] == 'needs_documentation'
    assert data['summary']['tracks_total'] == 6
    assert data['summary']['tracks_linked'] == 0
    assert any(x['key'] == 'trend_sample' and x['status'] == 'warning' for x in data['checks'])
    assert any('not a certification' in x for x in data['limitations'])
    csv_response = client.get(f'/api/benchmarks/{set_id}/readiness.csv')
    assert csv_response.status_code == 200
    assert 'metric_coverage' in csv_response.text


def test_readiness_counts_real_linked_measurements_and_metadata_separately(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'readiness_linked.sqlite3')
    main.init_db()
    with main.conn() as c:
        set_id = c.execute('SELECT id FROM benchmark_sets LIMIT 1').fetchone()['id']
        track_id = c.execute('SELECT id FROM benchmark_tracks WHERE benchmark_set_id=? AND year=2020', (set_id,)).fetchone()['id']
        cur = c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',
                        ('2026-12-05T00:00:00+00:00', 'reference.wav', json.dumps({'integrated_lufs_ebu_r128': -10.2})))
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (cur.lastrowid, track_id))
        c.execute('INSERT INTO dataset_recording_metadata(file_sha256,dataset_partition,recording_title,rights_status,source_reference,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',
                  ('a'*64, 'training', 'A recording', 'licensed', 'catalogue reference', 'now', 'now'))
    client = TestClient(main.app)
    data = client.get(f'/api/benchmarks/{set_id}/readiness').json()
    assert data['summary']['tracks_linked'] == 1
    assert data['metadata_summary']['recordings'] == 1
    assert data['metadata_summary']['documented_rights'] == 1
    assert data['metadata_summary']['source_references'] == 1
    assert {'metric': 'integrated_lufs_ebu_r128', 'tracks_with_measurement': 1} in data['metric_coverage']

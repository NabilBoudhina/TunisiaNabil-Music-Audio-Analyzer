import json
from fastapi.testclient import TestClient
import backend.main as main


def test_reference_benchmark_uses_only_linked_real_analysis_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'benchmark.sqlite3')
    main.init_db()
    with main.conn() as c:
        set_id = c.execute('SELECT id FROM benchmark_sets LIMIT 1').fetchone()['id']
        track_ids = {r['year']: r['id'] for r in c.execute('SELECT id,year FROM benchmark_tracks WHERE benchmark_set_id=?', (set_id,)).fetchall()}
        records = [
            ('Reference 1.wav', -12.0, 20.0, 100.0),
            ('Reference 2.wav', -10.0, 30.0, 110.0),
            ('Barrani.wav', -8.0, 40.0, 120.0),
        ]
        analysis_ids = []
        for filename, lufs, bass, centroid in records:
            result = {'file_name': filename, 'integrated_lufs_ebu_r128': lufs,
                      'spectral_centroid_hz_mean': centroid,
                      'frequency_bands': {'bass': {'energy_percent': bass}}}
            cur = c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',
                            ('2026-12-05T00:00:00+00:00', filename, json.dumps(result)))
            analysis_ids.append(cur.lastrowid)
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (analysis_ids[0], track_ids[2020]))
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (analysis_ids[1], track_ids[2021]))
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (analysis_ids[2], track_ids[2025]))
    client = TestClient(main.app)
    response = client.get(f'/api/benchmarks/{set_id}/report')
    assert response.status_code == 200
    data = response.json()
    assert data['linked_track_count'] == 3
    assert data['unlinked_track_count'] == 3
    assert data['reference_summary']['integrated_lufs_ebu_r128']['mean'] == -11.0
    barrani = next(x for x in data['tracks'] if x['year'] == 2025)
    assert barrani['experimental_deviations']['integrated_lufs_ebu_r128']['difference_from_reference_mean'] == 3.0
    assert abs(barrani['experimental_deviations']['integrated_lufs_ebu_r128']['z_score'] - (3.0 / (2 ** 0.5))) < 1e-12
    assert next(x for x in data['tracks'] if x['year'] == 2022)['analysis_available'] is False

    csv_response = client.get(f'/api/benchmarks/{set_id}/report.csv')
    assert csv_response.status_code == 200
    assert 'difference_from_reference_mean' in csv_response.text
    assert 'Barrani.wav' in csv_response.text


def test_reference_benchmark_unknown_set_returns_404(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'benchmark_missing.sqlite3')
    main.init_db()
    response = TestClient(main.app).get('/api/benchmarks/99999/report')
    assert response.status_code == 404


def test_reference_benchmark_academic_pdf_export(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'benchmark_pdf.sqlite3')
    main.init_db()
    with main.conn() as c:
        set_id = c.execute('SELECT id FROM benchmark_sets LIMIT 1').fetchone()['id']
        track_ids = {r['year']: r['id'] for r in c.execute(
            'SELECT id,year FROM benchmark_tracks WHERE benchmark_set_id=?', (set_id,)).fetchall()}
        records = [
            ('Ref A.wav', -12.0, 120.0),
            ('Ref B.wav', -10.0, 140.0),
            ('Barrani.wav', -8.0, 160.0),
        ]
        ids = []
        for filename, lufs, centroid in records:
            result = {'file_name': filename, 'integrated_lufs_ebu_r128': lufs,
                      'spectral_centroid_hz_mean': centroid}
            cur = c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',
                            ('2026-12-05T00:00:00+00:00', filename, json.dumps(result)))
            ids.append(cur.lastrowid)
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (ids[0], track_ids[2020]))
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (ids[1], track_ids[2021]))
        c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (ids[2], track_ids[2025]))
    response = TestClient(main.app).get(f'/api/benchmarks/{set_id}/report.pdf?lang=en')
    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/pdf'
    assert response.content.startswith(b'%PDF')
    assert 'tnmaa_benchmark_' in response.headers['content-disposition']


def test_reference_benchmark_pdf_unknown_set_returns_404(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'benchmark_pdf_missing.sqlite3')
    main.init_db()
    response = TestClient(main.app).get('/api/benchmarks/99999/report.pdf')
    assert response.status_code == 404

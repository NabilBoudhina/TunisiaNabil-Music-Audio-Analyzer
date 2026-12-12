import json
import pytest
from fastapi.testclient import TestClient
import backend.main as main


def _seed(tmp_path, monkeypatch, reference_records, experimental_record=None):
    monkeypatch.setattr(main, 'DB', tmp_path / 'evolution.sqlite3')
    main.init_db()
    with main.conn() as c:
        set_id = c.execute('SELECT id FROM benchmark_sets LIMIT 1').fetchone()['id']
        tracks = {r['year']: r['id'] for r in c.execute(
            'SELECT id,year FROM benchmark_tracks WHERE benchmark_set_id=?', (set_id,)).fetchall()}
        for year, filename, result in reference_records:
            cur = c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',
                            ('2026-12-05T00:00:00+00:00', filename, json.dumps(result)))
            c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (cur.lastrowid, tracks[year]))
        if experimental_record:
            filename, result = experimental_record
            cur = c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',
                            ('2026-12-05T00:00:00+00:00', filename, json.dumps(result)))
            c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?', (cur.lastrowid, tracks[2025]))
    return set_id


def test_evolution_fits_reference_trend_and_keeps_experimental_separate(tmp_path, monkeypatch):
    set_id = _seed(tmp_path, monkeypatch, [
        (2020, 'a.wav', {'integrated_lufs_ebu_r128': -12.0}),
        (2021, 'b.wav', {'integrated_lufs_ebu_r128': -10.0}),
        (2023, 'c.wav', {'integrated_lufs_ebu_r128': -6.0}),
    ], ('Barrani.wav', {'integrated_lufs_ebu_r128': -2.0}))
    client = TestClient(main.app)
    response = client.get(f'/api/benchmarks/{set_id}/evolution')
    assert response.status_code == 200
    data = response.json()
    item = data['series']['integrated_lufs_ebu_r128']
    assert [x['year'] for x in item['reference_points']] == [2020, 2021, 2023]
    assert len(item['experimental_points']) == 1
    assert item['trend']['n'] == 3
    assert item['trend']['slope_per_year'] == pytest.approx(2.0)
    assert item['trend']['pearson_r'] > 0.99
    csv_response = client.get(f'/api/benchmarks/{set_id}/evolution.csv')
    assert csv_response.status_code == 200
    assert 'trend_slope_per_year' in csv_response.text
    assert 'Barrani.wav' not in csv_response.text  # CSV contains track title, not source filename
    assert 'Barrani' in csv_response.text


def test_evolution_does_not_estimate_trend_from_two_years(tmp_path, monkeypatch):
    set_id = _seed(tmp_path, monkeypatch, [
        (2020, 'a.wav', {'rms_dbfs': -12.0}),
        (2021, 'b.wav', {'rms_dbfs': -10.0}),
    ])
    data = TestClient(main.app).get(f'/api/benchmarks/{set_id}/evolution').json()
    assert data['series']['rms_dbfs']['trend'] is None
    assert len(data['series']['rms_dbfs']['reference_points']) == 2


def test_evolution_omits_missing_measurements_without_imputation(tmp_path, monkeypatch):
    set_id = _seed(tmp_path, monkeypatch, [
        (2020, 'a.wav', {'spectral_centroid_hz_mean': 100.0}),
        (2021, 'b.wav', {'integrated_lufs_ebu_r128': -10.0}),
        (2022, 'c.wav', {'spectral_centroid_hz_mean': 120.0}),
    ])
    data = TestClient(main.app).get(f'/api/benchmarks/{set_id}/evolution').json()
    points = data['series']['spectral_centroid_hz_mean']['reference_points']
    assert [x['year'] for x in points] == [2020, 2022]
    assert data['series']['spectral_centroid_hz_mean']['trend'] is None

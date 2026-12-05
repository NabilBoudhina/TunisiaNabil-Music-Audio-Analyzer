import json
from fastapi.testclient import TestClient
import backend.main as main


def test_compare_saved_stem_analyses_and_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'comparison.sqlite3')
    main.init_db()
    with main.conn() as c:
        for job_id, filename, model, stem_hash, lufs, bass_pct in [
            ('job-a', 'Track A.wav', 'htdemucs', 'a' * 64, -12.0, 20.0),
            ('job-b', 'Track B.wav', 'htdemucs_ft', 'b' * 64, -10.0, 25.0),
        ]:
            c.execute(
                'INSERT INTO source_separation_jobs(id,created_at,source_file_name,source_sha256,model_name,status,output_dir,stems_json) VALUES(?,?,?,?,?,?,?,?)',
                (job_id, '2026-12-05T00:00:00+00:00', filename, ('c' if job_id == 'job-a' else 'd') * 64, model, 'completed', str(tmp_path), '{}'),
            )
            result = {
                'job_id': job_id, 'stem_name': 'bass', 'stem_sha256': stem_hash,
                'analysis': {
                    'duration_seconds': 120.0, 'integrated_lufs_ebu_r128': lufs,
                    'rms_dbfs': -15.0, 'frequency_bands': {'Bass': {'energy_percent': bass_pct}},
                }, 'specialized_summary': {'harmonic_energy_ratio': 0.7},
            }
            c.execute(
                'INSERT INTO source_stem_analyses(job_id,stem_name,stem_sha256,analyzed_at,result_json) VALUES(?,?,?,?,?)',
                (job_id, 'bass', stem_hash, '2026-12-05T00:01:00+00:00', json.dumps(result)),
            )
    client = TestClient(main.app)
    response = client.get('/api/source-separation/compare', params={'job_a': 'job-a', 'job_b': 'job-b', 'stem_name': 'bass'})
    assert response.status_code == 200
    data = response.json()
    by_metric = {item['metric']: item for item in data['metrics']}
    assert by_metric['integrated_lufs_ebu_r128']['difference_b_minus_a'] == 2.0
    assert by_metric['frequency_bands.Bass.energy_percent']['difference_b_minus_a'] == 5.0
    assert data['job_a']['stem_sha256'] == 'a' * 64
    csv_response = client.get('/api/source-separation/comparison.csv', params={'job_a': 'job-a', 'job_b': 'job-b', 'stem_name': 'bass'})
    assert csv_response.status_code == 200
    assert 'difference_b_minus_a' in csv_response.text


def test_comparison_requires_two_different_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'comparison.sqlite3')
    main.init_db()
    client = TestClient(main.app)
    response = client.get('/api/source-separation/compare', params={'job_a': 'same', 'job_b': 'same', 'stem_name': 'bass'})
    assert response.status_code == 400

import json
from fastapi.testclient import TestClient
import backend.main as main


def test_statistics_for_project(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "statistics.sqlite3")
    main.init_db()
    samples = [
        ("A.wav", -8.0, 10.0, 100.0),
        ("B.wav", -9.0, 12.0, 120.0),
        ("C.wav", -10.0, 14.0, 140.0),
        ("D.wav", -11.0, 16.0, 160.0),
    ]
    with main.conn() as connection:
        for name, lufs, rms, centroid in samples:
            result = {"file_name": name, "integrated_lufs_ebu_r128": lufs,
                      "rms_dbfs": rms, "spectral_centroid_hz_mean": centroid}
            connection.execute(
                "INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)",
                ("2026-12-05T10:00:00+00:00", name, json.dumps(result)),
            )
    client = TestClient(main.app)
    project = client.post("/api/projects", json={"name": "Statistical sample"}).json()
    assert client.post(f"/api/projects/{project['id']}/analyses", json={"analysis_ids": [1, 2, 3, 4]}).status_code == 200
    response = client.post("/api/statistics/analyze", json={"project_id": project["id"]})
    assert response.status_code == 200
    result = response.json()
    assert result["n_analyses"] == 4
    assert "integrated_lufs_ebu_r128" in result["features"]
    assert len(result["correlations"]["pearson"]["matrix"]) >= 2
    assert len(result["pca"]["scores"]) == 4
    assert len(result["clustering"]["clusters"]) == 4
    assert result["method_notes"]


def test_statistics_validation_and_missing_analysis(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "statistics_errors.sqlite3")
    main.init_db()
    client = TestClient(main.app)
    assert client.post("/api/statistics/analyze", json={"analysis_ids": [1, 2]}).status_code == 404
    assert client.post("/api/statistics/analyze", json={"analysis_ids": [1]}).status_code == 400


def test_constant_feature_returns_json_safe_null_correlations(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "statistics_constant.sqlite3")
    main.init_db()
    with main.conn() as connection:
        for i in range(3):
            result = {"constant_metric": 5.0, "varying_metric": float(i + 1)}
            connection.execute(
                "INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)",
                ("2026-12-05T10:00:00+00:00", f"track{i}.wav", json.dumps(result)),
            )
    client = TestClient(main.app)
    response = client.post("/api/statistics/analyze", json={"analysis_ids": [1, 2, 3]})
    assert response.status_code == 200
    assert response.json()["correlations"]["pearson"]["matrix"][0][1] is None

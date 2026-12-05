import json
from fastapi.testclient import TestClient
import backend.main as main


def test_project_session_benchmark_workflow(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "test.sqlite3")
    main.init_db()
    with main.conn() as connection:
        connection.execute(
            "INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)",
            ("2026-12-05T00:00:00+00:00", "Barrani.wav", json.dumps({"file_name": "Barrani.wav"})),
        )

    client = TestClient(main.app)
    created = client.post("/api/projects", json={"name": "Case study", "description": "2020–2025"})
    assert created.status_code == 200
    project_id = created.json()["id"]

    linked = client.post(f"/api/projects/{project_id}/analyses", json={"analysis_ids": [1]})
    assert linked.status_code == 200

    session = client.post(
        "/api/sessions",
        json={"project_id": project_id, "title": "Dynamics review", "purpose": "Compare dynamics", "notes": "Research notes", "analysis_ids": [1]},
    )
    assert session.status_code == 200
    assert client.get(f"/api/sessions/{session.json()['id']}").json()["analysis_ids"] == [1]

    benchmark = client.get("/api/benchmarks").json()
    assert len(benchmark) == 1
    assert [track["year"] for track in benchmark[0]["tracks"]] == [2020, 2021, 2022, 2023, 2024, 2025]
    experimental = benchmark[0]["tracks"][-1]
    assert experimental["role"] == "experimental"
    assert client.post(
        f"/api/benchmark-tracks/{experimental['id']}/link-analysis", json={"analysis_id": 1}
    ).status_code == 200

    deleted = client.delete(f"/api/projects/{project_id}")
    assert deleted.status_code == 200
    # Removing a project never deletes the original analysis record.
    assert client.get("/api/analyses").json()[0]["file_name"] == "Barrani.wav"

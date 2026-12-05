import json
from pathlib import Path
from fastapi.testclient import TestClient
import backend.main as main


def test_academic_reports_and_research_exports(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "reports.sqlite3")
    main.init_db()
    result = {
        "file_name": "Barrani.wav",
        "integrated_lufs_ebu_r128": -8.2,
        "rms_dbfs": -10.7,
        "frequency_bands": {"sub_bass": {"relative_energy_db": -6.1, "energy_percent": 24.1}},
        "measurement_notes": ["LRA is an approximate indicator; verify independently."],
    }
    with main.conn() as connection:
        connection.execute(
            "INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)",
            ("2026-12-05T10:00:00+00:00", "Barrani.wav", json.dumps(result)),
        )

    client = TestClient(main.app)
    project = client.post("/api/projects", json={"name": "TNMAA case study", "description": "Research sample"}).json()
    project_id = project["id"]
    assert client.post(f"/api/projects/{project_id}/analyses", json={"analysis_ids": [1]}).status_code == 200
    session = client.post("/api/sessions", json={"project_id": project_id, "title": "Methods review", "purpose": "Review metrics", "notes": "Repeatable analysis", "analysis_ids": [1]})
    assert session.status_code == 200

    analysis_pdf = client.get("/api/reports/analysis/1.pdf?lang=en")
    project_pdf = client.get(f"/api/reports/project/{project_id}.pdf?lang=fr")
    csv_export = client.get(f"/api/export.csv?project_id={project_id}")
    workbook = client.get("/api/export.xlsx")

    assert analysis_pdf.status_code == 200 and analysis_pdf.content.startswith(b"%PDF")
    assert project_pdf.status_code == 200 and project_pdf.content.startswith(b"%PDF")
    assert csv_export.status_code == 200 and "integrated lufs" in csv_export.text.lower()
    assert "Barrani.wav" in csv_export.text
    assert workbook.status_code == 200
    assert workbook.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument")


def test_report_routes_return_404_for_missing_records(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "missing.sqlite3")
    main.init_db()
    client = TestClient(main.app)
    assert client.get("/api/reports/analysis/999.pdf").status_code == 404
    assert client.get("/api/reports/project/999.pdf").status_code == 404

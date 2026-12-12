import json
import sqlite3

import pytest
from fastapi import HTTPException

from backend import main


@pytest.fixture
def analysis_db(monkeypatch, tmp_path):
    path = tmp_path / 'analyses.sqlite3'
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        'CREATE TABLE analyses (id INTEGER PRIMARY KEY, file_name TEXT, result_json TEXT)'
    )
    rows = [
        (1, 'Track A', {'integrated_lufs_ebu_r128': -8.0, 'rms_dbfs': -10.0}),
        (2, 'Track B', {'integrated_lufs_ebu_r128': -11.0, 'rms_dbfs': -13.0}),
        (3, 'Track C', {'integrated_lufs_ebu_r128': None}),
    ]
    for analysis_id, name, result in rows:
        connection.execute(
            'INSERT INTO analyses(id,file_name,result_json) VALUES(?,?,?)',
            (analysis_id, name, json.dumps({'file_name': name, **result})),
        )
    connection.commit()
    connection.close()

    def connect():
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        return db

    monkeypatch.setattr(main, 'conn', connect)
    return path


def test_relative_comparison_api_returns_values_and_reference_deltas(analysis_db):
    result = main.relative_analysis_comparison({'analysis_ids': [1, 2, 3], 'reference_id': 2})
    loudness = next(metric for metric in result['metrics'] if metric['metric'] == 'integrated_lufs_ebu_r128')
    assert [track['id'] for track in result['tracks']] == [1, 2, 3]
    assert loudness['unit'] == 'LUFS'
    assert loudness['values'][0]['delta_from_reference'] == pytest.approx(3.0)
    assert loudness['values'][2]['status'] == 'not_measured'
    assert result['ranking'] is None
    assert result['overall_quality_score'] is None


def test_relative_comparison_api_requires_unique_nonempty_ids(analysis_db):
    with pytest.raises(HTTPException) as empty:
        main.relative_analysis_comparison({'analysis_ids': []})
    assert empty.value.status_code == 400

    with pytest.raises(HTTPException) as duplicate:
        main.relative_analysis_comparison({'analysis_ids': [1, 1]})
    assert duplicate.value.status_code == 400


def test_relative_comparison_api_rejects_reference_outside_selection(analysis_db):
    with pytest.raises(HTTPException) as error:
        main.relative_analysis_comparison({'analysis_ids': [1, 2], 'reference_id': 3})
    assert error.value.status_code == 400


def test_relative_comparison_api_reports_missing_analysis_ids(analysis_db):
    with pytest.raises(HTTPException) as error:
        main.relative_analysis_comparison({'analysis_ids': [1, 99]})
    assert error.value.status_code == 404
    assert error.value.detail['missing_analysis_ids'] == [99]


def test_relative_comparison_api_caps_selection_at_28(analysis_db):
    with pytest.raises(HTTPException) as error:
        main.relative_analysis_comparison({'analysis_ids': list(range(1, 30))})
    assert error.value.status_code == 400

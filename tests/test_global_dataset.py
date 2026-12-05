from fastapi.testclient import TestClient
import backend.main as main


def test_global_music_taxonomy_is_separate_from_instrument_families(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'global.sqlite3')
    main.init_db()
    client = TestClient(main.app)
    taxonomy = client.get('/api/dataset/music-taxonomy')
    assert taxonomy.status_code == 200
    data = taxonomy.json()
    assert 'Mezwed' in data['genres']
    assert 'Jazz' in data['genres']
    assert 'Amapiano' in data['genres']
    assert any(item['name'] == 'Oud' for item in data['instruments'])
    assert any(item['name'] == 'Saxophone' for item in data['instruments'])
    assert 'licensed' in data['rights_statuses']
    assert 'genre' not in main.TIMBRE_FAMILIES


def test_recording_metadata_upsert_and_partition_filter(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'global.sqlite3')
    main.init_db()
    with main.conn() as c:
        main._save_recording_metadata(c, 'a' * 64, 'training', {
            'recording_title': 'Test track', 'artist_or_performer': 'Performer',
            'country': 'Tunisia', 'region': 'North Africa', 'tradition': 'Tunisian',
            'genre': 'Mezwed', 'subgenre': '', 'recording_year': '2025',
            'source_reference': 'local archive', 'rights_status': 'owned',
            'license_name': '', 'metadata_notes': 'Research copy'
        })
        main._save_recording_metadata(c, 'a' * 64, 'training', {
            'recording_title': 'Updated title', 'artist_or_performer': 'Performer',
            'country': 'Tunisia', 'region': 'North Africa', 'tradition': 'Tunisian',
            'genre': 'Mezwed', 'subgenre': '', 'recording_year': '2025',
            'source_reference': 'local archive', 'rights_status': 'owned',
            'license_name': '', 'metadata_notes': 'Updated'
        })
    client = TestClient(main.app)
    rows = client.get('/api/dataset/recording-metadata?partition=training').json()
    assert len(rows) == 1
    assert rows[0]['recording_title'] == 'Updated title'
    assert rows[0]['dataset_partition'] == 'training'
    assert client.get('/api/dataset/recording-metadata?partition=external_test').json() == []


def test_recording_metadata_rejects_invalid_rights_and_year(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', tmp_path / 'global.sqlite3')
    main.init_db()
    from fastapi import HTTPException
    with main.conn() as c:
        try:
            main._save_recording_metadata(c, 'b' * 64, 'training', {'rights_status': 'free_download', 'recording_year': ''})
        except HTTPException as exc:
            assert exc.status_code == 400
        else:
            raise AssertionError('Invalid rights status should be rejected')
        try:
            main._save_recording_metadata(c, 'c' * 64, 'training', {'rights_status': 'unknown', 'recording_year': '2500'})
        except HTTPException as exc:
            assert exc.status_code == 400
        else:
            raise AssertionError('Invalid year should be rejected')

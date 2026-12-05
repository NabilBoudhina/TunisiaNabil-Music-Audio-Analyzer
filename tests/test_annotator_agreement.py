from fastapi.testclient import TestClient
import backend.main as main
from backend.dataset_quality import pairwise_annotator_agreement


def _row(annotator, label, start=0.0, end=2.0, digest='a'*64):
    return {'annotator': annotator, 'instrument_family': label, 'instrument_label': label,
            'file_sha256': digest, 'start_s': start, 'end_s': end}


def test_pairwise_cohen_kappa_perfect_agreement():
    rows=[]
    for i, label in enumerate(['strings_bowed','percussion','strings_bowed','percussion','winds_woodwind','winds_woodwind','percussion','strings_bowed','winds_woodwind','percussion']):
        rows.extend([_row('A',label,start=i*3,end=i*3+2),_row('B',label,start=i*3,end=i*3+2)])
    result=pairwise_annotator_agreement(rows)
    pair=result['pairwise_results'][0]
    assert pair['matched_segments']==10
    assert pair['observed_agreement']==1.0
    assert pair['cohen_kappa']==1.0
    assert pair['status']=='descriptive_estimate'


def test_pairwise_agreement_excludes_same_annotator_conflicts_and_unmatched_segments():
    rows=[_row('A','percussion'),_row('A','strings_bowed'),_row('B','percussion'),_row('C','voice',start=10,end=12)]
    result=pairwise_annotator_agreement(rows)
    assert result['excluded_same_annotator_conflicts']==1
    assert result['pairwise_results']==[]
    assert result['status']=='insufficient_overlap'


def test_agreement_api_is_partitioned_and_validates_parameters(tmp_path, monkeypatch):
    monkeypatch.setattr(main,'DB',tmp_path/'agreement.sqlite3')
    main.init_db()
    with main.conn() as c:
        for table in ('timbre_dataset_annotations','external_test_annotations'):
            for annotator in ('A','B'):
                c.execute(f'''INSERT INTO {table}(created_at,file_name,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source,notes,feature_json)
                              VALUES('now','x.wav',?,0,2,'percussion','Darbuka',?,'human-listening','','{{}}')''',('b'*64,annotator))
    client=TestClient(main.app)
    training=client.get('/api/dataset/annotator-agreement?partition=training').json()
    external=client.get('/api/dataset/annotator-agreement?partition=external_test').json()
    assert training['dataset_partition']=='training'
    assert external['dataset_partition']=='external_test'
    assert training['matched_segment_count']==1
    assert external['matched_segment_count']==1
    assert client.get('/api/dataset/annotator-agreement?partition=all').status_code==400
    assert client.get('/api/dataset/annotator-agreement?label_field=genre').status_code==400

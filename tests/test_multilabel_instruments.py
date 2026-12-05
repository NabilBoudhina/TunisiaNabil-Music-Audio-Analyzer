import json
from backend.multilabel_instruments import multilabel_readiness, evaluate_multilabel_baseline


def make_rows():
    rows=[]
    # Six independent source recordings: three dominated by Oud, three by Ney.
    for i in range(3):
        rows.append({'annotation_id':i+1,'file_sha256':f'oud-source-{i}','labels':['Oud'],'feature_json':json.dumps({'spectral':{'centroid':100+i,'mfcc':[1+i,2+i]},'rhythm':{'onset':0.1}})})
    for i in range(3):
        rows.append({'annotation_id':i+10,'file_sha256':f'ney-source-{i}','labels':['Ney'],'feature_json':json.dumps({'spectral':{'centroid':1000+i,'mfcc':[8+i,9+i]},'rhythm':{'onset':0.8}})})
    return rows


def test_multilabel_readiness_counts_independent_recordings():
    result=multilabel_readiness(make_rows())
    assert result['status']=='ready_for_exploratory_multilabel_baseline'
    assert result['label_recording_counts']=={'Ney':3,'Oud':3}


def test_multilabel_grouped_baseline_has_no_source_overlap():
    result=evaluate_multilabel_baseline(make_rows())
    assert result['train_source_hashes']
    assert result['test_source_hashes']
    assert not set(result['train_source_hashes']) & set(result['test_source_hashes'])
    assert set(result['labels'])=={'Ney','Oud'}
    assert 0 <= result['hamming_loss'] <= 1
    assert 0 <= result['micro_f1'] <= 1


def test_multilabel_readiness_blocks_underrepresented_labels():
    rows=make_rows()[:2]
    result=multilabel_readiness(rows)
    assert result['status']=='data_collection_needed'
    assert result['blockers']


def test_underrepresented_label_does_not_block_eligible_labels():
    rows=make_rows()
    rows.append({'annotation_id':99,'file_sha256':'rare-source','labels':['Rare instrument'],'feature_json':json.dumps({'spectral':{'centroid':500,'mfcc':[4,5]},'rhythm':{'onset':0.4}})})
    result=evaluate_multilabel_baseline(rows)
    assert set(result['labels'])=={'Ney','Oud'}

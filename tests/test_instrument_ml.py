import json
import pytest
from backend.instrument_ml import dataset_readiness, evaluate_nearest_centroid


def row(digest, label, offset=0.0):
    # Deliberately compact synthetic descriptor payload for deterministic tests.
    payload = {
        "rms": {"mean": 0.2 + offset, "std": 0.01},
        "spectral_centroid_hz": {"mean": 1000 + offset * 1000, "std": 30},
        "mfcc_13": [{"mean": i * 0.1 + offset, "std": 0.02} for i in range(13)],
    }
    return {"file_sha256": digest, "instrument_family": label, "feature_json": json.dumps(payload)}


def test_readiness_requires_independent_recordings_per_class():
    rows = [row('a1', 'voice'), row('a2', 'voice'), row('b1', 'percussion'), row('b2', 'percussion')]
    result = dataset_readiness(rows)
    assert result['status'] == 'data_collection_needed'
    assert result['class_recording_counts']['voice'] == 2
    assert result['feature_dimensions'] > 0


def test_grouped_baseline_has_no_recording_hash_leakage():
    rows = []
    for label, offset in [('voice', 0.0), ('percussion', 2.0), ('strings_bowed', 4.0)]:
        for index in range(4):
            digest = f'{label}-{index}'
            rows.append(row(digest, label, offset + index * 0.001))
            # Multiple segments from one recording are grouped before the split.
            rows.append(row(digest, label, offset + index * 0.001 + 0.0001))
    result = evaluate_nearest_centroid(rows)
    assert result['test_recordings'] >= 3
    assert set(result['train_source_hashes']).isdisjoint(result['test_source_hashes'])
    assert set(result['classes']) == {'voice', 'percussion', 'strings_bowed'}
    assert 0 <= result['accuracy'] <= 1
    assert 0 <= result['macro_f1'] <= 1


def test_baseline_refuses_small_dataset():
    rows = [row('v1', 'voice'), row('p1', 'percussion'), row('s1', 'strings_bowed')]
    with pytest.raises(ValueError, match='Dataset is not ready'):
        evaluate_nearest_centroid(rows)

import hashlib
import json
import pytest

from backend.instrument_ml import evaluate_repeated_grouped_holdout


def _rows(recordings_per_class=5):
    rows = []
    centers = {"voice": 0.0, "strings_bowed": 5.0, "percussion": 10.0}
    for label, center in centers.items():
        for index in range(recordings_per_class):
            digest = hashlib.sha256(f"{label}-recording-{index}".encode()).hexdigest()
            features = {
                "mfcc": [center + index * 0.03, center + 1 + index * 0.02],
                "spectral": {"centroid": center + 2 + index * 0.01, "flatness": 0.1 + index * 0.001},
            }
            rows.append({"file_sha256": digest, "instrument_family": label,
                         "feature_json": json.dumps(features)})
    return rows


def test_repeated_grouped_holdout_is_deterministic_and_leakage_safe():
    rows = _rows()
    first = evaluate_repeated_grouped_holdout(rows, repeats=8)
    second = evaluate_repeated_grouped_holdout(rows, repeats=8)
    assert first == second
    assert first["repeats"] == 8
    assert first["leakage_checks_passed"] is True
    assert len(first["folds"]) == 8
    assert all(not (set(f["train_source_hashes"]) & set(f["test_source_hashes"])) for f in first["folds"])
    assert set(first["classes"]) == {"voice", "strings_bowed", "percussion"}
    assert "not k-fold cross-validation" in first["evaluation"]


def test_repeated_grouped_holdout_requires_three_to_thirty_repeats():
    with pytest.raises(ValueError, match="between 3 and 30"):
        evaluate_repeated_grouped_holdout(_rows(), repeats=2)
    with pytest.raises(ValueError, match="between 3 and 30"):
        evaluate_repeated_grouped_holdout(_rows(), repeats=31)


def test_repeated_grouped_holdout_requires_enough_independent_recordings():
    with pytest.raises(ValueError, match="Dataset is not ready"):
        evaluate_repeated_grouped_holdout(_rows(recordings_per_class=2), repeats=3)

import hashlib
import json
import pytest

from backend.instrument_ml import evaluate_external_dataset


def dataset(prefix, per_class=4):
    rows = []
    centers = {"voice": 0.0, "strings_bowed": 4.0, "percussion": 8.0}
    for label, center in centers.items():
        for index in range(per_class):
            digest = hashlib.sha256(f"{prefix}-{label}-{index}".encode()).hexdigest()
            payload = {
                "mfcc": [center + index * 0.02, center + 0.5 + index * 0.01, center + 1.0],
                "spectral": {"centroid": center + 2.0, "flatness": 0.05 + index * 0.002},
            }
            rows.append({"file_sha256": digest, "instrument_family": label,
                         "feature_json": json.dumps(payload)})
    return rows


def test_external_evaluation_uses_disjoint_recordings_and_reports_all_baselines():
    result = evaluate_external_dataset(dataset("train"), dataset("external", per_class=2))
    assert result["evaluation"].startswith("fixed external recording-level test")
    assert result["leakage_check_passed"] is True
    assert result["source_hash_overlap"] == []
    assert set(result["models"]) == {"nearest_centroid", "knn_3", "gaussian_nb"}
    assert result["external_source_recordings"] == 6
    assert result["training_source_recordings"] == 12
    assert all(0 <= model["accuracy"] <= 1 for model in result["models"].values())
    assert result["warnings"]  # fewer than three independent external recordings per class


def test_external_evaluation_blocks_exact_source_overlap():
    training = dataset("train")
    external = dataset("external")
    external[0]["file_sha256"] = training[0]["file_sha256"]
    with pytest.raises(ValueError, match="hashes overlap"):
        evaluate_external_dataset(training, external)


def test_external_evaluation_requires_each_training_class_in_external_set():
    training = dataset("train")
    external = [row for row in dataset("external") if row["instrument_family"] != "percussion"]
    with pytest.raises(ValueError, match="missing training classes"):
        evaluate_external_dataset(training, external)


def test_external_evaluation_rejects_unseen_external_label():
    training = dataset("train")
    external = dataset("external")
    external[0]["instrument_family"] = "oud_unknown_class"
    with pytest.raises(ValueError, match="labels absent from training"):
        evaluate_external_dataset(training, external)


def test_external_evaluation_is_deterministic():
    training, external = dataset("train"), dataset("external")
    assert evaluate_external_dataset(training, external) == evaluate_external_dataset(training, external)

import hashlib
import json
import pytest

from backend.instrument_ml import evaluate_model_comparison


def rows(recordings_per_class=6):
    output = []
    centers = {"voice": 0.0, "strings_bowed": 4.0, "percussion": 8.0}
    for label, center in centers.items():
        for index in range(recordings_per_class):
            digest = hashlib.sha256(f"{label}-{index}".encode()).hexdigest()
            payload = {
                "mfcc": [center + index * 0.02, center + 0.5 + index * 0.01, center + 1.0],
                "spectral": {"centroid": center + 2.0, "flatness": 0.05 + index * 0.002},
            }
            output.append({"file_sha256": digest, "instrument_family": label,
                           "feature_json": json.dumps(payload)})
    return output


def test_model_comparison_is_deterministic_and_uses_same_grouped_splits():
    first = evaluate_model_comparison(rows(), repeats=6)
    second = evaluate_model_comparison(rows(), repeats=6)
    assert first == second
    assert set(first["models"]) == {"nearest_centroid", "knn_3", "gaussian_nb"}
    assert first["leakage_checks_passed"] is True
    assert first["repeats"] == 6
    for model in first["models"].values():
        assert len(model["folds"]) == 6
        assert all(set(fold["train_source_hashes"]).isdisjoint(fold["test_source_hashes"])
                   for fold in model["folds"])
    # All algorithms are evaluated on the exact same repeat-specific test groups.
    folds = [first["models"][name]["folds"] for name in first["models"]]
    for repeat in range(6):
        assert len({tuple(fold[repeat]["test_source_hashes"]) for fold in folds}) == 1


def test_model_comparison_reports_bounded_metrics_and_order():
    result = evaluate_model_comparison(rows(), repeats=3)
    assert len(result["exploratory_macro_f1_order"]) == 3
    for model in result["models"].values():
        for metric in ("accuracy", "macro_f1"):
            assert 0 <= model[metric]["mean"] <= 1
            assert model[metric]["std"] >= 0


def test_model_comparison_requires_valid_repeat_count():
    with pytest.raises(ValueError, match="between 3 and 30"):
        evaluate_model_comparison(rows(), repeats=2)


def test_model_comparison_requires_ready_dataset():
    with pytest.raises(ValueError, match="Dataset is not ready"):
        evaluate_model_comparison(rows(recordings_per_class=2), repeats=3)


def test_model_comparison_reports_deterministic_permutation_feature_importance():
    first = evaluate_model_comparison(rows(), repeats=3)
    second = evaluate_model_comparison(rows(), repeats=3)
    for model_name in ("nearest_centroid", "knn_3", "gaussian_nb"):
        importance = first["models"][model_name]["feature_importance"]
        assert importance == second["models"][model_name]["feature_importance"]
        assert importance
        assert {item["feature"] for item in importance} == set(first["feature_names"])
        assert all(item["permutation_observations"] == 15 for item in importance)
        assert all(-1 <= item["macro_f1_drop_mean"] <= 1 for item in importance)
        assert all(item["macro_f1_drop_std"] >= 0 for item in importance)


def test_permutation_importance_is_not_reported_as_causal():
    result = evaluate_model_comparison(rows(), repeats=3)
    assert any("Permutation importance" in note for note in result["limitations"])



def test_feature_importance_reports_repeat_level_stability():
    result = evaluate_model_comparison(rows(), repeats=4)
    for model in result["models"].values():
        importance = model["feature_importance"]
        assert importance
        for item in importance:
            assert item["repeat_observations"] == 4
            assert 0 <= item["positive_repeat_fraction"] <= 1
            assert item["rank_std"] >= 0
            assert 1 <= item["mean_rank"] <= len(importance)
            assert item["repeat_mean_drop_std"] >= 0

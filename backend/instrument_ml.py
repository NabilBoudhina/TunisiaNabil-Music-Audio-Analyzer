"""Leakage-aware baseline evaluation for human-labelled instrument datasets.

This is a research-readiness and baseline-evaluation tool, not a production
instrument recognizer. It aggregates segments by source recording before a
grouped holdout so segments from the same recording cannot occur in both sets.
"""
from __future__ import annotations
import hashlib
import json
from collections import defaultdict
from typing import Iterable
import numpy as np

EXCLUDED_LABELS = {"unknown", "other"}
MIN_CLASSES = 3
MIN_RECORDINGS_PER_CLASS = 3
MIN_TRAIN_RECORDINGS_PER_CLASS = 2


def _flatten_numeric(value, prefix=""):
    if isinstance(value, dict):
        for key in sorted(value):
            yield from _flatten_numeric(value[key], f"{prefix}.{key}" if prefix else str(key))
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            yield from _flatten_numeric(item, f"{prefix}[{index}]")
    elif isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool):
        number = float(value)
        if np.isfinite(number):
            yield prefix, number


def _feature_map(feature_json):
    payload = json.loads(feature_json) if isinstance(feature_json, str) else feature_json
    return dict(_flatten_numeric(payload))


def _dataset_rows(rows: Iterable[dict]):
    rows = list(rows)
    vectors = []
    for row in rows:
        try:
            features = _feature_map(row["feature_json"])
        except (ValueError, TypeError, KeyError):
            continue
        vectors.append((str(row["file_sha256"]), str(row["instrument_family"]), features))
    if not vectors:
        return [], []
    # Keep only feature dimensions present in every row to avoid imputing missing values.
    common = sorted(set.intersection(*(set(item[2]) for item in vectors)))
    if not common:
        return [], []
    # First average multiple annotated segments from the same source recording and class.
    grouped = defaultdict(list)
    for digest, label, features in vectors:
        if label not in EXCLUDED_LABELS:
            grouped[(digest, label)].append([features[key] for key in common])
    records = []
    for (digest, label), samples in sorted(grouped.items()):
        records.append({"group": digest, "label": label, "vector": np.mean(np.asarray(samples, dtype=float), axis=0)})
    return records, common


def dataset_readiness(rows: Iterable[dict]):
    rows = list(rows)
    records, feature_names = _dataset_rows(rows)
    by_class = defaultdict(set)
    for record in records:
        by_class[record["label"]].add(record["group"])
    class_counts = {label: len(groups) for label, groups in sorted(by_class.items())}
    eligible = {label: count for label, count in class_counts.items() if count >= MIN_RECORDINGS_PER_CLASS}
    blockers = []
    if len(eligible) < MIN_CLASSES:
        blockers.append(f"At least {MIN_CLASSES} instrument families need {MIN_RECORDINGS_PER_CLASS} or more distinct source recordings each.")
    for label, count in class_counts.items():
        if count < MIN_RECORDINGS_PER_CLASS:
            blockers.append(f"{label}: {count} distinct recording(s); needs {MIN_RECORDINGS_PER_CLASS}.")
    return {
        "status": "ready_for_baseline_evaluation" if len(eligible) >= MIN_CLASSES and not blockers else "data_collection_needed",
        "annotation_segments": len(rows),
        "usable_recording_class_pairs": len(records),
        "feature_dimensions": len(feature_names),
        "class_recording_counts": class_counts,
        "eligible_classes": sorted(eligible),
        "minimum_requirements": {"instrument_families": MIN_CLASSES, "distinct_recordings_per_family": MIN_RECORDINGS_PER_CLASS, "train_recordings_per_family": MIN_TRAIN_RECORDINGS_PER_CLASS},
        "blockers": blockers,
        "method_note": "Counts are based on distinct SHA-256 source recordings, not segment count. Unknown/other labels are excluded from baseline evaluation."
    }


def _grouped_holdout(records):
    labels = sorted({r["label"] for r in records})
    groups_by_label = {label: {r["group"] for r in records if r["label"] == label} for label in labels}
    if len(labels) < MIN_CLASSES or any(len(groups_by_label[label]) < MIN_RECORDINGS_PER_CLASS for label in labels):
        raise ValueError("Insufficient independent recordings. Collect at least three instrument families with three distinct recordings per family.")
    # Select one distinct recording group for each class where possible. A recording
    # hash is assigned wholly to test or train, never split at segment level.
    test_groups = set()
    for label in labels:
        if any(g in test_groups for g in groups_by_label[label]):
            continue
        candidates = [g for g in sorted(groups_by_label[label]) if g not in test_groups]
        if not candidates:
            raise ValueError("A leakage-safe grouped holdout could not retain enough training recordings per class. Add more independent recordings.")
        # Deterministic choice: stable hash ordering, independent of insertion order.
        candidates.sort(key=lambda g: hashlib.sha256((label + g).encode()).hexdigest())
        chosen = next((g for g in candidates if all(len(groups_by_label[other] - (test_groups | {g})) >= MIN_TRAIN_RECORDINGS_PER_CLASS for other in labels if other in {r['label'] for r in records if r['group'] == g})), candidates[0])
        test_groups.add(chosen)
    train = [r for r in records if r["group"] not in test_groups]
    test = [r for r in records if r["group"] in test_groups]
    train_labels = {r["label"] for r in train}
    test_labels = {r["label"] for r in test}
    if any(sum(1 for r in train if r["label"] == label) < MIN_TRAIN_RECORDINGS_PER_CLASS for label in labels):
        raise ValueError("Grouped holdout left too few independent training recordings in one or more classes. Add more recordings per class.")
    if not set(labels).issubset(train_labels & test_labels):
        raise ValueError("Each class must be represented in both train and test groups. Add independent recordings.")
    return train, test


def evaluate_nearest_centroid(rows: Iterable[dict]):
    rows = list(rows)
    records, feature_names = _dataset_rows(rows)
    readiness = dataset_readiness(rows)
    if readiness["status"] != "ready_for_baseline_evaluation":
        raise ValueError("Dataset is not ready: " + " ".join(readiness["blockers"]))
    train, test = _grouped_holdout(records)
    labels = sorted({r["label"] for r in records})
    x_train = np.asarray([r["vector"] for r in train], dtype=float)
    x_test = np.asarray([r["vector"] for r in test], dtype=float)
    mean = np.mean(x_train, axis=0)
    scale = np.std(x_train, axis=0)
    scale[scale < 1e-9] = 1.0
    x_train = (x_train - mean) / scale
    x_test = (x_test - mean) / scale
    centroids = {label: np.mean([x_train[i] for i, r in enumerate(train) if r["label"] == label], axis=0) for label in labels}
    predictions, truth = [], []
    for vector, record in zip(x_test, test):
        predicted = min(labels, key=lambda label: float(np.linalg.norm(vector - centroids[label])))
        predictions.append(predicted)
        truth.append(record["label"])
    matrix = {actual: {predicted: 0 for predicted in labels} for actual in labels}
    for actual, predicted in zip(truth, predictions):
        matrix[actual][predicted] += 1
    per_class = {}
    f1_values = []
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in labels if other != label)
        fn = sum(matrix[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4), "test_recordings": sum(matrix[label].values())}
        f1_values.append(f1)
    accuracy = sum(a == p for a, p in zip(truth, predictions)) / len(truth) if truth else 0.0
    return {
        "model": "standardized_nearest_centroid_baseline",
        "evaluation": "single deterministic recording-group holdout",
        "accuracy": round(accuracy, 4),
        "macro_f1": round(float(np.mean(f1_values)), 4),
        "classes": labels,
        "confusion_matrix": matrix,
        "per_class_metrics": per_class,
        "train_recordings": len(train),
        "test_recordings": len(test),
        "feature_dimensions": len(feature_names),
        "feature_names": feature_names,
        "train_source_hashes": sorted({r["group"] for r in train}),
        "test_source_hashes": sorted({r["group"] for r in test}),
        "limitations": [
            "This is a simple baseline, not a validated production instrument recognizer.",
            "A single grouped holdout can have high variance; use repeated grouped cross-validation and an external test collection before scientific claims.",
            "Labels and source recordings are assumed to be correct; mixed ensembles and overlapping sources remain difficult.",
            "Results apply only to the supplied dataset and selected acoustic descriptors."
        ]
    }


def _grouped_repeat_split(records, repeat_index: int):
    """Create one deterministic, recording-group holdout for a repeat.

    A complete source recording (SHA-256 group) is assigned to one side only.
    Groups may carry more than one label; the greedy selection covers every label
    in test while retaining at least two training recordings per label.
    """
    labels = sorted({r["label"] for r in records})
    groups_to_labels = defaultdict(set)
    label_groups = {label: set() for label in labels}
    for record in records:
        groups_to_labels[record["group"]].add(record["label"])
        label_groups[record["label"]].add(record["group"])

    selected = set()
    uncovered = set(labels)
    while uncovered:
        candidates = []
        for group, group_labels in groups_to_labels.items():
            if group in selected or not (group_labels & uncovered):
                continue
            # Keep at least MIN_TRAIN_RECORDINGS_PER_CLASS independent groups
            # for every label represented by the candidate source recording.
            if any(len(label_groups[label] - selected - {group}) < MIN_TRAIN_RECORDINGS_PER_CLASS
                   for label in group_labels):
                continue
            candidates.append(group)
        if not candidates:
            raise ValueError(
                "Could not construct a leakage-safe repeated holdout for every class. "
                "Add more independent source recordings per instrument family."
            )
        candidates.sort(key=lambda group: (
            -len(groups_to_labels[group] & uncovered),
            hashlib.sha256(f"{repeat_index}:{group}".encode()).hexdigest()
        ))
        chosen = candidates[0]
        selected.add(chosen)
        uncovered -= groups_to_labels[chosen]

    train = [r for r in records if r["group"] not in selected]
    test = [r for r in records if r["group"] in selected]
    if not test or any(not any(r["label"] == label for r in test) for label in labels):
        raise ValueError("Repeated grouped holdout did not represent every class in the test set.")
    if any(sum(r["label"] == label for r in train) < MIN_TRAIN_RECORDINGS_PER_CLASS for label in labels):
        raise ValueError("Repeated grouped holdout left too few training recordings for a class.")
    return train, test


def _score_nearest_centroid_split(train, test, labels):
    x_train = np.asarray([r["vector"] for r in train], dtype=float)
    x_test = np.asarray([r["vector"] for r in test], dtype=float)
    mean = np.mean(x_train, axis=0)
    scale = np.std(x_train, axis=0)
    scale[scale < 1e-9] = 1.0
    x_train = (x_train - mean) / scale
    x_test = (x_test - mean) / scale
    centroids = {
        label: np.mean([x_train[i] for i, record in enumerate(train) if record["label"] == label], axis=0)
        for label in labels
    }
    matrix = {actual: {predicted: 0 for predicted in labels} for actual in labels}
    for vector, record in zip(x_test, test):
        predicted = min(labels, key=lambda label: float(np.linalg.norm(vector - centroids[label])))
        matrix[record["label"]][predicted] += 1

    per_class = {}
    f1_values = []
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in labels if other != label)
        fn = sum(matrix[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1,
                            "test_recordings": sum(matrix[label].values())}
        f1_values.append(f1)
    total = sum(sum(row.values()) for row in matrix.values())
    correct = sum(matrix[label][label] for label in labels)
    return {"accuracy": correct / total if total else 0.0,
            "macro_f1": float(np.mean(f1_values)) if f1_values else 0.0,
            "confusion_matrix": matrix, "per_class_metrics": per_class,
            "train_recordings": len(train), "test_recordings": len(test),
            "train_source_hashes": sorted({r["group"] for r in train}),
            "test_source_hashes": sorted({r["group"] for r in test})}


def evaluate_repeated_grouped_holdout(rows: Iterable[dict], repeats: int = 10):
    """Evaluate the nearest-centroid baseline across repeated grouped holdouts.

    This is repeated holdout validation, not k-fold cross-validation. Only the
    supplied rows are evaluated; callers should pass human-accepted annotations.
    """
    if not isinstance(repeats, int) or repeats < 3 or repeats > 30:
        raise ValueError("repeats must be an integer between 3 and 30.")
    rows = list(rows)
    records, feature_names = _dataset_rows(rows)
    readiness = dataset_readiness(rows)
    if readiness["status"] != "ready_for_baseline_evaluation":
        raise ValueError("Dataset is not ready: " + " ".join(readiness["blockers"]))
    labels = sorted({r["label"] for r in records})
    folds = []
    for repeat in range(repeats):
        train, test = _grouped_repeat_split(records, repeat)
        scored = _score_nearest_centroid_split(train, test, labels)
        folds.append({"repeat": repeat + 1,
                      "accuracy": round(scored["accuracy"], 4),
                      "macro_f1": round(scored["macro_f1"], 4),
                      "train_recordings": scored["train_recordings"],
                      "test_recordings": scored["test_recordings"],
                      "train_source_hashes": scored["train_source_hashes"],
                      "test_source_hashes": scored["test_source_hashes"],
                      "per_class_metrics": {k: {m: round(v[m], 4) for m in ("precision", "recall", "f1")}
                                             for k, v in scored["per_class_metrics"].items()}})

    accuracy_values = np.asarray([f["accuracy"] for f in folds], dtype=float)
    f1_values = np.asarray([f["macro_f1"] for f in folds], dtype=float)
    class_summary = {}
    for label in labels:
        class_summary[label] = {}
        for metric in ("precision", "recall", "f1"):
            values = np.asarray([f["per_class_metrics"][label][metric] for f in folds], dtype=float)
            class_summary[label][metric] = {"mean": round(float(np.mean(values)), 4),
                                            "std": round(float(np.std(values)), 4)}

    # Explicitly verify no source recording crosses the train/test boundary in any repeat.
    leakage_checks = [not (set(f["train_source_hashes"]) & set(f["test_source_hashes"])) for f in folds]
    return {
        "model": "standardized_nearest_centroid_baseline",
        "evaluation": "repeated deterministic recording-group holdout (not k-fold cross-validation)",
        "repeats": repeats,
        "accuracy": {"mean": round(float(np.mean(accuracy_values)), 4), "std": round(float(np.std(accuracy_values)), 4)},
        "macro_f1": {"mean": round(float(np.mean(f1_values)), 4), "std": round(float(np.std(f1_values)), 4)},
        "classes": labels,
        "per_class_summary": class_summary,
        "feature_dimensions": len(feature_names),
        "feature_names": feature_names,
        "leakage_checks_passed": all(leakage_checks),
        "folds": folds,
        "readiness": readiness,
        "limitations": [
            "This is a simple nearest-centroid baseline, not a production instrument recognizer.",
            "Repeated grouped holdout estimates split sensitivity; it is not k-fold cross-validation and does not replace an external test collection.",
            "Only human-accepted annotations should be supplied; label correctness still depends on reviewer expertise.",
            "Results apply only to the supplied dataset, source recordings and selected acoustic descriptors.",
            "Polyphonic mixtures, overlapping sources, recording conditions and class imbalance may affect performance."
        ]
    }


def _predict_model(model_name, x_train, y_train, x_test, labels):
    """Fit a small deterministic classifier using training data only."""
    if model_name == "nearest_centroid":
        centers = {
            label: np.mean(x_train[np.asarray(y_train) == label], axis=0)
            for label in labels
        }
        return [min(labels, key=lambda label: float(np.linalg.norm(vector - centers[label])))
                for vector in x_test]
    if model_name == "knn_3":
        predictions = []
        for vector in x_test:
            distances = np.linalg.norm(x_train - vector, axis=1)
            nearest = np.argsort(distances, kind="stable")[:min(3, len(y_train))]
            votes = defaultdict(float)
            for index in nearest:
                # Inverse-distance voting; exact matches receive a finite dominant weight.
                weight = 1.0 / max(float(distances[index]), 1e-12)
                votes[y_train[index]] += weight
            predictions.append(min(labels, key=lambda label: (-votes[label], label)))
        return predictions
    if model_name == "gaussian_nb":
        predictions = []
        eps = 1e-9
        parameters = {}
        priors = {}
        for label in labels:
            class_vectors = x_train[np.asarray(y_train) == label]
            parameters[label] = (np.mean(class_vectors, axis=0), np.maximum(np.var(class_vectors, axis=0), eps))
            priors[label] = len(class_vectors) / len(y_train)
        for vector in x_test:
            scores = {}
            for label in labels:
                mean, variance = parameters[label]
                scores[label] = (np.log(priors[label]) - 0.5 * np.sum(np.log(2 * np.pi * variance))
                                 - 0.5 * np.sum(((vector - mean) ** 2) / variance))
            predictions.append(max(labels, key=lambda label: (scores[label], label)))
        return predictions
    raise ValueError(f"Unknown model: {model_name}")


def _classification_metrics(truth, predictions, labels):
    matrix = {actual: {predicted: 0 for predicted in labels} for actual in labels}
    for actual, predicted in zip(truth, predictions):
        matrix[actual][predicted] += 1
    per_class = {}
    f1_values = []
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in labels if other != label)
        fn = sum(matrix[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1}
        f1_values.append(f1)
    accuracy = sum(a == p for a, p in zip(truth, predictions)) / len(truth) if truth else 0.0
    return {"accuracy": accuracy, "macro_f1": float(np.mean(f1_values)) if f1_values else 0.0,
            "per_class_metrics": per_class, "confusion_matrix": matrix}


def _permutation_importance_for_split(model_name, x_train, y_train, x_test, y_test, labels,
                                       baseline_macro_f1, repeat_index, feature_names,
                                       permutations_per_feature=5):
    """Estimate held-out permutation importance for one grouped split.

    Each feature column is shuffled only within the held-out test matrix. The
    classifier and scaler remain fitted on the training split. Positive values
    mean that disrupting the feature reduced Macro-F1; negative values can occur
    from sampling noise or when the feature is unhelpful on this small test set.
    """
    importance = {name: [] for name in feature_names}
    for feature_index, feature_name in enumerate(feature_names):
        drops = []
        for permutation_index in range(permutations_per_feature):
            rng = np.random.default_rng(100_000 * (repeat_index + 1)
                                       + 1_000 * (feature_index + 1)
                                       + permutation_index)
            permuted = np.array(x_test, dtype=float, copy=True)
            permuted[:, feature_index] = permuted[rng.permutation(len(permuted)), feature_index]
            predictions = _predict_model(model_name, x_train, y_train, permuted, labels)
            score = _classification_metrics(y_test, predictions, labels)["macro_f1"]
            drops.append(float(baseline_macro_f1 - score))
        importance[feature_name].extend(drops)
    return importance


def evaluate_model_comparison(rows: Iterable[dict], repeats: int = 10):
    """Compare simple classifiers on identical repeated recording-group holdouts.

    This is an exploratory algorithm benchmark, not nested CV or an external test.
    Scaling is fitted independently on each training split only.
    """
    if not isinstance(repeats, int) or repeats < 3 or repeats > 30:
        raise ValueError("repeats must be an integer between 3 and 30.")
    rows = list(rows)
    records, feature_names = _dataset_rows(rows)
    readiness = dataset_readiness(rows)
    if readiness["status"] != "ready_for_baseline_evaluation":
        raise ValueError("Dataset is not ready: " + " ".join(readiness["blockers"]))
    labels = sorted({record["label"] for record in records})
    model_names = ("nearest_centroid", "knn_3", "gaussian_nb")
    fold_results = {name: [] for name in model_names}
    importance_results = {name: defaultdict(list) for name in model_names}
    importance_repeat_means = {name: defaultdict(list) for name in model_names}
    leakage_checks = []
    for repeat in range(repeats):
        train, test = _grouped_repeat_split(records, repeat)
        x_train = np.asarray([record["vector"] for record in train], dtype=float)
        x_test = np.asarray([record["vector"] for record in test], dtype=float)
        y_train = [record["label"] for record in train]
        y_test = [record["label"] for record in test]
        mean = np.mean(x_train, axis=0)
        scale = np.std(x_train, axis=0)
        scale[scale < 1e-9] = 1.0
        x_train = (x_train - mean) / scale
        x_test = (x_test - mean) / scale
        train_hashes = sorted({record["group"] for record in train})
        test_hashes = sorted({record["group"] for record in test})
        leakage_checks.append(not (set(train_hashes) & set(test_hashes)))
        for model_name in model_names:
            predictions = _predict_model(model_name, x_train, y_train, x_test, labels)
            metrics = _classification_metrics(y_test, predictions, labels)
            split_importance = _permutation_importance_for_split(
                model_name, x_train, y_train, x_test, y_test, labels,
                metrics["macro_f1"], repeat, feature_names,
            )
            for feature_name, drops in split_importance.items():
                importance_results[model_name][feature_name].extend(drops)
                # Keep one mean importance value per independent grouped split.
                # Stability summaries below describe split sensitivity, not inferential CIs.
                importance_repeat_means[model_name][feature_name].append(float(np.mean(drops)))
            fold_results[model_name].append({
                "repeat": repeat + 1,
                "accuracy": round(metrics["accuracy"], 4),
                "macro_f1": round(metrics["macro_f1"], 4),
                "train_recordings": len(train), "test_recordings": len(test),
                "per_class_metrics": {label: {key: round(value, 4) for key, value in values.items()}
                                      for label, values in metrics["per_class_metrics"].items()},
                "confusion_matrix": metrics["confusion_matrix"],
                "train_source_hashes": train_hashes, "test_source_hashes": test_hashes,
            })
    summaries = {}
    for model_name, folds in fold_results.items():
        accuracy = np.asarray([fold["accuracy"] for fold in folds], dtype=float)
        macro_f1 = np.asarray([fold["macro_f1"] for fold in folds], dtype=float)
        feature_importance = []
        per_feature_repeat_means = importance_repeat_means[model_name]
        # Rank features separately within each repeat, then summarize rank stability.
        repeat_rank_maps = []
        for repeat_index in range(repeats):
            ranked = sorted(
                feature_names,
                key=lambda feature: (-per_feature_repeat_means[feature][repeat_index], feature)
            )
            repeat_rank_maps.append({feature: rank + 1 for rank, feature in enumerate(ranked)})
        for feature_name, drops in importance_results[model_name].items():
            values = np.asarray(drops, dtype=float)
            repeat_values = np.asarray(per_feature_repeat_means[feature_name], dtype=float)
            ranks = np.asarray([mapping[feature_name] for mapping in repeat_rank_maps], dtype=float)
            feature_importance.append({
                "feature": feature_name,
                "macro_f1_drop_mean": round(float(np.mean(values)), 4),
                "macro_f1_drop_std": round(float(np.std(values)), 4),
                "permutation_observations": int(len(values)),
                "repeat_mean_drop_mean": round(float(np.mean(repeat_values)), 4),
                "repeat_mean_drop_std": round(float(np.std(repeat_values)), 4),
                "positive_repeat_fraction": round(float(np.mean(repeat_values > 0)), 4),
                "mean_rank": round(float(np.mean(ranks)), 3),
                "rank_std": round(float(np.std(ranks)), 3),
                "repeat_observations": int(len(repeat_values)),
            })
        feature_importance.sort(key=lambda item: (-item["repeat_mean_drop_mean"], item["feature"]))
        summaries[model_name] = {
            "accuracy": {"mean": round(float(np.mean(accuracy)), 4), "std": round(float(np.std(accuracy)), 4)},
            "macro_f1": {"mean": round(float(np.mean(macro_f1)), 4), "std": round(float(np.std(macro_f1)), 4)},
            "feature_importance": feature_importance,
            "folds": folds,
        }
    exploratory_order = sorted(model_names, key=lambda name: (-summaries[name]["macro_f1"]["mean"], name))
    return {
        "evaluation": "exploratory model comparison on identical repeated recording-group holdouts; not nested cross-validation",
        "repeats": repeats, "classes": labels, "feature_dimensions": len(feature_names),
        "feature_names": feature_names, "models": summaries,
        "exploratory_macro_f1_order": exploratory_order,
        "leakage_checks_passed": all(leakage_checks),
        "readiness": readiness,
        "limitations": [
            "The three classifiers are simple research baselines, not production instrument recognizers.",
            "The exploratory ordering is not an unbiased final model selection; no nested validation or hyperparameter tuning is performed.",
            "Repeated grouped holdout is not k-fold cross-validation and does not replace a genuinely external test collection.",
            "Grouping uses exact source-file SHA-256; alternate encodings or excerpts from the same performance may evade this check.",
            "Feature scaling is fitted on training data only. Dataset labels still require expert review; polyphonic mixtures and recording conditions may affect results.",
            "Permutation importance is measured on small held-out groups and may be unstable; correlated features can share or mask importance. Repeat-level positive fractions and rank dispersion describe sensitivity to the sampled grouped splits, not inferential confidence intervals. It describes this dataset/model evaluation, not causal influence or universal acoustic importance."
        ]
    }



def evaluate_external_dataset(training_rows: Iterable[dict], external_rows: Iterable[dict]):
    """Fit baseline classifiers on accepted training recordings and score a fixed,
    separately curated external collection. No external samples are used for fitting.
    """
    training_rows = list(training_rows)
    external_rows = list(external_rows)
    if not training_rows:
        raise ValueError("No accepted training annotations are available.")
    if not external_rows:
        raise ValueError("No accepted external-test annotations are available.")

    training_hashes = {str(row.get("file_sha256", "")) for row in training_rows}
    external_hashes = {str(row.get("file_sha256", "")) for row in external_rows}
    training_hashes.discard("")
    external_hashes.discard("")
    overlap = sorted(training_hashes & external_hashes)
    if overlap:
        raise ValueError(
            "External validation blocked: source-file SHA-256 hashes overlap between "
            "training and external test collections. Use genuinely independent recordings."
        )

    combined_records, feature_names = _dataset_rows(training_rows + external_rows)
    if not combined_records or not feature_names:
        raise ValueError("Could not construct a common numeric feature vector for both collections.")

    training_records = [r for r in combined_records if r["group"] in training_hashes]
    external_records = [r for r in combined_records if r["group"] in external_hashes]
    if not training_records or not external_records:
        raise ValueError("Training or external collection contains no usable labelled recordings.")

    training_labels = sorted({r["label"] for r in training_records})
    external_labels = sorted({r["label"] for r in external_records})
    if len(training_labels) < MIN_CLASSES:
        raise ValueError(f"Training collection must contain at least {MIN_CLASSES} instrument families.")
    unseen = sorted(set(external_labels) - set(training_labels))
    if unseen:
        raise ValueError("External collection contains labels absent from training: " + ", ".join(unseen))
    missing = sorted(set(training_labels) - set(external_labels))
    if missing:
        raise ValueError("External collection is missing training classes: " + ", ".join(missing))

    training_counts = {
        label: len({r["group"] for r in training_records if r["label"] == label})
        for label in training_labels
    }
    external_counts = {
        label: len({r["group"] for r in external_records if r["label"] == label})
        for label in training_labels
    }
    insufficient_training = {label: count for label, count in training_counts.items()
                             if count < MIN_RECORDINGS_PER_CLASS}
    if insufficient_training:
        details = ", ".join(f"{label}={count}" for label, count in insufficient_training.items())
        raise ValueError("Training data is not ready (need at least three distinct source recordings per class): " + details)
    if any(count < 1 for count in external_counts.values()):
        raise ValueError("At least one independent external source recording is required for every class.")

    x_train = np.asarray([r["vector"] for r in training_records], dtype=float)
    x_external = np.asarray([r["vector"] for r in external_records], dtype=float)
    y_train = [r["label"] for r in training_records]
    y_external = [r["label"] for r in external_records]

    # Fit scaling on training data only. External data is transformed using these parameters.
    mean = np.mean(x_train, axis=0)
    scale = np.std(x_train, axis=0)
    scale[scale < 1e-9] = 1.0
    x_train_scaled = (x_train - mean) / scale
    x_external_scaled = (x_external - mean) / scale

    model_names = ("nearest_centroid", "knn_3", "gaussian_nb")
    model_results = {}
    for model_name in model_names:
        predictions = _predict_model(model_name, x_train_scaled, y_train,
                                     x_external_scaled, training_labels)
        metrics = _classification_metrics(y_external, predictions, training_labels)
        model_results[model_name] = {
            "accuracy": round(metrics["accuracy"], 4),
            "macro_f1": round(metrics["macro_f1"], 4),
            "per_class_metrics": {
                label: {key: round(value, 4) for key, value in values.items()}
                for label, values in metrics["per_class_metrics"].items()
            },
            "confusion_matrix": metrics["confusion_matrix"],
            "predictions": [
                {"source_file_sha256": record["group"], "actual": actual,
                 "predicted": predicted, "correct": actual == predicted}
                for record, actual, predicted in zip(external_records, y_external, predictions)
            ],
        }

    low_sample_classes = sorted(label for label, count in external_counts.items() if count < 3)
    return {
        "evaluation": "fixed external recording-level test; external data excluded from model fitting",
        "training_source_recordings": len(training_hashes),
        "external_source_recordings": len(external_hashes),
        "training_recording_counts_by_class": training_counts,
        "external_recording_counts_by_class": external_counts,
        "classes": training_labels,
        "feature_dimensions": len(feature_names),
        "feature_names": feature_names,
        "models": model_results,
        "source_hash_overlap": overlap,
        "leakage_check_passed": not overlap,
        "warnings": (
            ["Some external classes have fewer than three independent source recordings; "
             "class-level metrics are highly uncertain: " + ", ".join(low_sample_classes)]
            if low_sample_classes else []
        ) + [
            "This external test collection must remain frozen and must not be used for model selection or tuning.",
            "Results apply to the submitted recordings, labels, feature extraction and baseline classifiers.",
            "The three algorithms are exploratory baselines, not production instrument recognizers.",
            "Recording-level independence is checked by exact SHA-256; alternate encodings or excerpts from the same performance may evade this check.",
            "Polyphonic mixtures, source overlap, recording conditions and label quality may affect performance."
        ],
    }

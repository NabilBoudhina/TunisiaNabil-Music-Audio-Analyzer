"""Exploratory multi-label instrument-presence baseline.

A segment may contain several instruments. Labels are human supplied and must
be reviewed independently. Splits are grouped by complete source recording.
This module is a research baseline, not a production source-separation system.
"""
from __future__ import annotations
import hashlib, json
from collections import defaultdict
import numpy as np

MIN_RECORDINGS_PER_LABEL = 3
MIN_TRAIN_RECORDINGS_PER_LABEL = 2
MIN_LABELS = 2


def _flatten(value, prefix=""):
    if isinstance(value, dict):
        for key in sorted(value):
            yield from _flatten(value[key], f"{prefix}.{key}" if prefix else str(key))
    elif isinstance(value, (list, tuple)):
        for i, item in enumerate(value):
            yield from _flatten(item, f"{prefix}[{i}]")
    elif isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool):
        number = float(value)
        if np.isfinite(number):
            yield prefix, number


def prepare_multilabel_rows(rows):
    usable = []
    for row in rows:
        try:
            payload = json.loads(row["feature_json"]) if isinstance(row["feature_json"], str) else row["feature_json"]
            features = dict(_flatten(payload))
            labels = sorted({str(x).strip() for x in row.get("labels", []) if str(x).strip()})
            if features and labels:
                usable.append({"group": str(row["file_sha256"]), "labels": labels, "features": features, "annotation_id": int(row["annotation_id"])})
        except (ValueError, TypeError, KeyError):
            continue
    if not usable:
        return [], []
    common = sorted(set.intersection(*(set(x["features"]) for x in usable)))
    records = []
    for item in usable:
        vector = np.asarray([item["features"][key] for key in common], dtype=float)
        if np.all(np.isfinite(vector)):
            records.append({**item, "vector": vector})
    return records, common


def multilabel_readiness(rows):
    records, features = prepare_multilabel_rows(rows)
    label_groups = defaultdict(set)
    for record in records:
        for label in record["labels"]:
            label_groups[label].add(record["group"])
    counts = {label: len(groups) for label, groups in sorted(label_groups.items())}
    eligible = {label: n for label, n in counts.items() if n >= MIN_RECORDINGS_PER_LABEL}
    blockers = []
    warnings = []
    if len(eligible) < MIN_LABELS:
        blockers.append(f"At least {MIN_LABELS} instrument labels need {MIN_RECORDINGS_PER_LABEL} independent source recordings each.")
    for label, n in counts.items():
        if n < MIN_RECORDINGS_PER_LABEL:
            warnings.append(f"{label}: {n} independent recording(s); needs {MIN_RECORDINGS_PER_LABEL} to enter the baseline.")
    return {
        "status": "ready_for_exploratory_multilabel_baseline" if len(eligible) >= MIN_LABELS else "data_collection_needed",
        "accepted_segment_annotations": len(records),
        "feature_dimensions": len(features),
        "label_recording_counts": counts,
        "eligible_labels": sorted(eligible),
        "minimum_requirements": {"instrument_labels": MIN_LABELS, "distinct_recordings_per_label": MIN_RECORDINGS_PER_LABEL, "training_recordings_per_label": MIN_TRAIN_RECORDINGS_PER_LABEL},
        "blockers": blockers,
        "warnings": warnings,
        "method_note": "A segment may have multiple human-reviewed instrument-presence labels. Counts use distinct source SHA-256 hashes. Only accepted segment reviews and accepted instrument-presence labels are included."
    }


def _group_split(records, labels):
    group_labels = defaultdict(set)
    label_groups = {label: set() for label in labels}
    for record in records:
        group_labels[record["group"]].update(record["labels"])
        for label in record["labels"]:
            label_groups.setdefault(label, set()).add(record["group"])
    selected, uncovered = set(), set(labels)
    while uncovered:
        candidates = []
        for group, present in group_labels.items():
            if group in selected or not (present & uncovered):
                continue
            if any(len(label_groups[label] - selected - {group}) < MIN_TRAIN_RECORDINGS_PER_LABEL for label in present if label in label_groups):
                continue
            candidates.append(group)
        if not candidates:
            raise ValueError("Cannot create a leakage-safe group holdout for every label while retaining two training recordings per label. Collect more independent recordings.")
        candidates.sort(key=lambda g: (-len(group_labels[g] & uncovered), hashlib.sha256(("tnmaa-multilabel-v093:" + g).encode()).hexdigest()))
        chosen = candidates[0]
        selected.add(chosen)
        uncovered -= group_labels[chosen]
    train = [r for r in records if r["group"] not in selected]
    test = [r for r in records if r["group"] in selected]
    return train, test


def evaluate_multilabel_baseline(rows):
    records, feature_names = prepare_multilabel_rows(rows)
    readiness = multilabel_readiness(rows)
    if readiness["status"] != "ready_for_exploratory_multilabel_baseline":
        raise ValueError("Multi-label dataset is not ready: " + " ".join(readiness["blockers"]))
    labels = readiness["eligible_labels"]
    # Underrepresented labels remain visible in readiness but are excluded from
    # this baseline so they cannot block otherwise eligible classes.
    records = [{**r, "labels": [label for label in r["labels"] if label in labels]} for r in records]
    records = [r for r in records if r["labels"]]
    train, test = _group_split(records, labels)
    # Keep only labels eligible in the readiness report; a segment can carry many labels.
    x_train = np.asarray([r["vector"] for r in train], dtype=float)
    x_test = np.asarray([r["vector"] for r in test], dtype=float)
    mean = np.mean(x_train, axis=0)
    scale = np.std(x_train, axis=0)
    scale[scale < 1e-9] = 1.0
    x_train, x_test = (x_train - mean) / scale, (x_test - mean) / scale
    y_train = np.asarray([[int(label in r["labels"]) for label in labels] for r in train], dtype=int)
    y_test = np.asarray([[int(label in r["labels"]) for label in labels] for r in test], dtype=int)
    predictions = np.zeros_like(y_test)
    per_label = {}
    for j, label in enumerate(labels):
        positive = x_train[y_train[:, j] == 1]
        negative = x_train[y_train[:, j] == 0]
        if not len(positive) or not len(negative):
            raise ValueError(f"Label {label} needs both positive and negative training segments for one-vs-rest centroid scoring.")
        pos_centroid, neg_centroid = positive.mean(axis=0), negative.mean(axis=0)
        d_pos = np.linalg.norm(x_test - pos_centroid, axis=1)
        d_neg = np.linalg.norm(x_test - neg_centroid, axis=1)
        predictions[:, j] = (d_pos < d_neg).astype(int)
        tp = int(np.sum((predictions[:, j] == 1) & (y_test[:, j] == 1)))
        fp = int(np.sum((predictions[:, j] == 1) & (y_test[:, j] == 0)))
        fn = int(np.sum((predictions[:, j] == 0) & (y_test[:, j] == 1)))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_label[label] = {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4), "test_positive_segments": int(y_test[:, j].sum()), "predicted_positive_segments": int(predictions[:, j].sum())}
    tp = int(np.sum((predictions == 1) & (y_test == 1)))
    fp = int(np.sum((predictions == 1) & (y_test == 0)))
    fn = int(np.sum((predictions == 0) & (y_test == 1)))
    micro_p = tp / (tp + fp) if tp + fp else 0.0
    micro_r = tp / (tp + fn) if tp + fn else 0.0
    micro_f1 = 2 * micro_p * micro_r / (micro_p + micro_r) if micro_p + micro_r else 0.0
    return {
        "model": "standardized_one_vs_rest_nearest_centroid_multilabel_baseline",
        "evaluation": "single deterministic source-recording-group holdout",
        "labels": labels,
        "per_label_metrics": per_label,
        "macro_f1": round(float(np.mean([v["f1"] for v in per_label.values()])), 4),
        "micro_precision": round(micro_p, 4), "micro_recall": round(micro_r, 4), "micro_f1": round(micro_f1, 4),
        "hamming_loss": round(float(np.mean(predictions != y_test)), 4),
        "subset_accuracy": round(float(np.mean(np.all(predictions == y_test, axis=1))), 4),
        "train_segments": len(train), "test_segments": len(test), "train_recordings": len({r["group"] for r in train}), "test_recordings": len({r["group"] for r in test}),
        "feature_dimensions": len(feature_names), "feature_names": feature_names,
        "train_source_hashes": sorted({r["group"] for r in train}), "test_source_hashes": sorted({r["group"] for r in test}),
        "limitations": ["Exploratory baseline only; not a production instrument recognizer.", "Uses hand-engineered acoustic descriptors and one-vs-rest nearest centroids.", "A segment may contain overlapping instruments; labels must be supplied and reviewed by humans.", "A single group holdout has high variance; freeze an independent external test set before scientific performance claims.", "Results apply only to the supplied recordings, labels and feature representation."]
    }

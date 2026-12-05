"""Reproducible descriptive and multivariate statistics for TNMAA.

Only numeric scalar measurements stored in analysis result JSON are used.
No values are imputed; analyses with missing values for a selected feature are
excluded from that feature's calculation and complete cases are used for PCA
and clustering. Correlation/PCA are exploratory, not causal evidence.
"""
from __future__ import annotations
import math
from typing import Any
import numpy as np
from scipy.stats import pearsonr, spearmanr
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import pdist

_EXCLUDED = {"analysis_id", "sample_rate_hz", "channels", "duration_seconds", "bit_depth", "created_at"}


def _flatten_numeric(value: Any, prefix: str = "") -> dict[str, float]:
    out: dict[str, float] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            out.update(_flatten_numeric(item, name))
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
        leaf = prefix.rsplit(".", 1)[-1].lower()
        if math.isfinite(number) and leaf not in _EXCLUDED and not leaf.endswith("_id"):
            out[prefix] = number
    return out


def analyze_statistics(records: list[dict], selected_metrics: list[str] | None = None) -> dict:
    if len(records) < 2:
        raise ValueError("At least two analyzed audio files are required")
    flattened = [_flatten_numeric(r.get("result", {})) for r in records]
    common = set(flattened[0])
    for row in flattened[1:]:
        common.intersection_update(row)
    features = sorted(common)
    if selected_metrics:
        unknown = sorted(set(selected_metrics) - set(features))
        if unknown:
            raise ValueError(f"Selected metrics are not common numeric measurements: {unknown}")
        features = list(selected_metrics)
    if len(features) < 2:
        raise ValueError("At least two common numeric measurements are required")
    matrix = np.asarray([[row[k] for k in features] for row in flattened], dtype=float)
    if not np.isfinite(matrix).all():
        raise ValueError("Non-finite measurements cannot be analyzed")

    descriptive = {}
    for j, name in enumerate(features):
        col = matrix[:, j]
        q1, median, q3 = np.percentile(col, [25, 50, 75])
        descriptive[name] = {
            "n": int(len(col)), "mean": float(np.mean(col)),
            "standard_deviation_sample": float(np.std(col, ddof=1)) if len(col) > 1 else None,
            "median": float(median), "q1": float(q1), "q3": float(q3),
            "minimum": float(np.min(col)), "maximum": float(np.max(col)),
        }

    def corr(method: str):
        values = [[1.0 if i == j else None for j in range(len(features))] for i in range(len(features))]
        p_values = [[0.0 if i == j else None for j in range(len(features))] for i in range(len(features))]
        for i in range(len(features)):
            for j in range(i + 1, len(features)):
                if np.std(matrix[:, i]) == 0 or np.std(matrix[:, j]) == 0:
                    coefficient, pvalue = None, None
                elif method == "pearson":
                    coefficient, pvalue = pearsonr(matrix[:, i], matrix[:, j])
                else:
                    coefficient, pvalue = spearmanr(matrix[:, i], matrix[:, j])
                values[i][j] = values[j][i] = None if coefficient is None else float(coefficient)
                p_values[i][j] = p_values[j][i] = None if pvalue is None else float(pvalue)
        return {"matrix": values, "p_values": p_values}

    means = matrix.mean(axis=0)
    scales = matrix.std(axis=0, ddof=1)
    safe_scales = np.where(scales == 0, 1.0, scales)
    z = (matrix - means) / safe_scales
    u, singular, vt = np.linalg.svd(z, full_matrices=False)
    denom = max(len(records) - 1, 1)
    eigenvalues = singular ** 2 / denom
    total = float(eigenvalues.sum())
    explained = (eigenvalues / total).tolist() if total > 0 else [0.0] * len(eigenvalues)
    components = vt.tolist()
    scores = (u * singular).tolist()

    cluster_result = None
    if len(records) >= 2:
        if len(records) == 2:
            distance = float(np.linalg.norm(z[0] - z[1]))
            cluster_result = {"method": "euclidean_single_pair", "distance": distance,
                              "clusters": [{"analysis_id": records[0]["id"], "cluster": 1},
                                           {"analysis_id": records[1]["id"], "cluster": 2}]}
        else:
            distances = pdist(z, metric="euclidean")
            tree = linkage(distances, method="ward")
            labels = fcluster(tree, t=min(3, len(records)-1), criterion="maxclust")
            cluster_result = {"method": "hierarchical_ward_euclidean_zscore", "clusters": [
                {"analysis_id": records[i]["id"], "file_name": records[i]["file_name"], "cluster": int(labels[i])}
                for i in range(len(records))]}

    return {
        "n_analyses": len(records), "analysis_ids": [r["id"] for r in records],
        "files": [{"analysis_id": r["id"], "file_name": r["file_name"]} for r in records],
        "features": features, "descriptive_statistics": descriptive,
        "correlations": {"pearson": corr("pearson"), "spearman": corr("spearman")},
        "pca": {"standardization": "z-score using sample standard deviation; zero-variance features scaled by 1",
                "explained_variance_ratio": explained,
                "components": components,
                "scores": [{"analysis_id": records[i]["id"], "file_name": records[i]["file_name"], "coordinates": scores[i]}
                           for i in range(len(records))]},
        "clustering": cluster_result,
        "method_notes": [
            "Only numeric scalar measurements common to every selected analysis were used.",
            "No missing values were imputed; only complete-case measurements were included.",
            "Pearson assesses linear association; Spearman assesses rank-based monotonic association.",
            "P-values are exploratory and are not adjusted for multiple comparisons.",
            "PCA and clustering are exploratory descriptions, not evidence of causation or stylistic influence.",
            "Small sample sizes limit inferential conclusions; report the number of analyzed tracks."
        ]
    }

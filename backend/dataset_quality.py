"""Quality-control summaries for the human-labelled timbre dataset.

Flags are review prompts, not automatic corrections: overlapping sources may be
legitimate polyphony, and only a qualified reviewer can adjudicate labels.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from typing import Iterable

VALID_REVIEW_STATUSES = {"pending", "accepted", "rejected"}


def annotation_quality_report(rows: Iterable[dict], reviews: Iterable[dict] = ()) -> dict:
    rows = [dict(r) for r in rows]
    review_by_id = {int(r["annotation_id"]): dict(r) for r in reviews}
    by_id = {int(r["id"]): r for r in rows}
    family_counts = Counter()
    annotator_counts = Counter()
    source_counts = Counter()
    flags = []
    exact_segments = defaultdict(list)
    for row in rows:
        rid = int(row["id"])
        family = str(row.get("instrument_family") or "unknown")
        family_counts[family] += 1
        annotator = str(row.get("annotator") or "").strip()
        annotator_counts[annotator or "(not supplied)"] += 1
        source_counts[str(row.get("annotation_source") or "(not supplied)")] += 1
        start = float(row.get("start_s") or 0)
        end = float(row.get("end_s") or 0)
        digest = str(row.get("file_sha256") or "")
        review = review_by_id.get(rid, {})
        status = review.get("status", "pending")
        row_flags = []
        if not annotator:
            row_flags.append("missing_annotator")
        if not str(row.get("instrument_label") or "").strip():
            row_flags.append("missing_instrument_label")
        if end <= start or start < 0:
            row_flags.append("invalid_time_range")
        if family in {"unknown", "other"}:
            row_flags.append("non_specific_family")
        if status == "pending":
            row_flags.append("awaiting_review")
        for flag in row_flags:
            flags.append({"annotation_id": rid, "flag": flag, "review_status": status})
        exact_segments[(digest, round(start, 3), round(end, 3))].append(row)
    duplicate_groups = []
    overlap_conflicts = []
    by_file = defaultdict(list)
    for key, group in exact_segments.items():
        if len(group) > 1:
            labels = sorted({str(r.get("instrument_family") or "unknown") for r in group})
            duplicate_groups.append({"file_sha256": key[0], "start_s": key[1], "end_s": key[2],
                                     "annotation_ids": [int(r["id"]) for r in group],
                                     "families": labels, "conflicting_labels": len(labels) > 1})
    for row in rows:
        by_file[str(row.get("file_sha256") or "")].append(row)
    for digest, group in by_file.items():
        ordered = sorted(group, key=lambda r: (float(r.get("start_s") or 0), float(r.get("end_s") or 0), int(r["id"])))
        for i, left in enumerate(ordered):
            for right in ordered[i + 1:]:
                ls, le = float(left.get("start_s") or 0), float(left.get("end_s") or 0)
                rs, re = float(right.get("start_s") or 0), float(right.get("end_s") or 0)
                if rs >= le:
                    break
                lf, rf = str(left.get("instrument_family") or "unknown"), str(right.get("instrument_family") or "unknown")
                if max(ls, rs) < min(le, re) and lf != rf:
                    overlap_conflicts.append({"file_sha256": digest, "annotation_ids": [int(left["id"]), int(right["id"])],
                                              "overlap_start_s": round(max(ls, rs), 3), "overlap_end_s": round(min(le, re), 3),
                                              "families": [lf, rf], "note": "May be valid polyphony; verify by listening."})
    status_counts = Counter(review_by_id.get(int(r["id"]), {}).get("status", "pending") for r in rows)
    return {
        "annotation_count": len(rows),
        "review_status_counts": {s: status_counts.get(s, 0) for s in sorted(VALID_REVIEW_STATUSES)},
        "family_counts": dict(sorted(family_counts.items())),
        "annotator_counts": dict(sorted(annotator_counts.items())),
        "annotation_source_counts": dict(sorted(source_counts.items())),
        "quality_flags": flags,
        "exact_duplicate_segments": duplicate_groups,
        "overlapping_different_family_pairs": overlap_conflicts,
        "reviewed_count": status_counts.get("accepted", 0) + status_counts.get("rejected", 0),
        "method_note": "Automated checks identify missing metadata, duplicate time ranges and overlapping different-family labels. They do not determine the correct instrument; overlapping labels can represent legitimate polyphony and require human review."
    }


def pairwise_annotator_agreement(rows: Iterable[dict], label_field: str = "instrument_family") -> dict:
    """Compute pairwise nominal Cohen's kappa on exactly matched source segments.

    A segment is matched by source SHA-256 and start/end times rounded to 10 ms.
    Repeated conflicting labels from the same annotator on one segment are
    excluded rather than silently resolved. This is descriptive agreement,
    not proof that any annotator's label is correct.
    """
    if label_field not in {"instrument_family", "instrument_label"}:
        raise ValueError("label_field must be instrument_family or instrument_label")
    from collections import defaultdict
    import math

    segment_votes = defaultdict(lambda: defaultdict(list))
    annotators = set()
    for raw in rows:
        row = dict(raw)
        annotator = str(row.get("annotator") or "").strip()
        digest = str(row.get("file_sha256") or "").strip()
        label = str(row.get(label_field) or "").strip()
        if not annotator or not digest or not label:
            continue
        try:
            start = round(float(row.get("start_s")), 2)
            end = round(float(row.get("end_s")), 2)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            continue
        key = (digest, start, end)
        segment_votes[key][annotator].append(label)
        annotators.add(annotator)

    # Retain a vote only if the annotator supplied one unambiguous label.
    matched = defaultdict(dict)
    excluded_conflicts = 0
    for key, votes in segment_votes.items():
        for annotator, labels in votes.items():
            unique = set(labels)
            if len(unique) == 1:
                matched[key][annotator] = next(iter(unique))
            else:
                excluded_conflicts += 1
    annotators = sorted(annotators)
    pairs = []
    for i, left in enumerate(annotators):
        for right in annotators[i + 1:]:
            common = [(v[left], v[right]) for v in matched.values() if left in v and right in v]
            n = len(common)
            if not n:
                continue
            labels = sorted({x for pair in common for x in pair})
            observed = sum(a == b for a, b in common) / n
            left_counts = {label: sum(a == label for a, _ in common) for label in labels}
            right_counts = {label: sum(b == label for _, b in common) for label in labels}
            expected = sum(left_counts[label] * right_counts[label] for label in labels) / (n * n)
            kappa = None if abs(1.0 - expected) < 1e-12 else (observed - expected) / (1.0 - expected)
            pairs.append({
                "annotator_a": left,
                "annotator_b": right,
                "matched_segments": n,
                "labels": labels,
                "observed_agreement": round(observed, 4),
                "expected_agreement": round(expected, 4),
                "cohen_kappa": None if kappa is None else round(kappa, 4),
                "status": "insufficient_segments" if n < 10 else ("kappa_undefined" if kappa is None else "descriptive_estimate"),
            })
    total_matched_segments = sum(1 for votes in matched.values() if len(votes) >= 2)
    return {
        "label_field": label_field,
        "annotators": annotators,
        "annotator_count": len(annotators),
        "matched_segment_count": total_matched_segments,
        "pairwise_results": pairs,
        "excluded_same_annotator_conflicts": excluded_conflicts,
        "status": "available" if pairs else "insufficient_overlap",
        "matching_rule": "Same source SHA-256 and start/end times rounded to 0.01 seconds; only segments with one unambiguous label per annotator are compared.",
        "interpretation_note": "Cohen's kappa is a chance-corrected descriptive agreement statistic for two annotators on matched segments. Values are not a measure of truth or instrument-recognition accuracy. Small samples, class imbalance and ambiguous/polyphonic audio can distort interpretation; pairs with fewer than 10 matched segments are flagged as insufficient.",
    }

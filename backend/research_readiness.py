"""Transparent research-readiness checks for the TNMAA benchmark corpus.

This module reports coverage and documentation gaps. It does not certify
scientific validity, audio quality, rights ownership, or representativeness.
"""
from __future__ import annotations
from typing import Any


def build_research_readiness(report: dict[str, Any], metadata_summary: dict[str, Any] | None = None) -> dict[str, Any]:
    tracks = report.get("tracks", [])
    references = [t for t in tracks if t.get("role") == "reference"]
    experimental = [t for t in tracks if t.get("role") == "experimental"]
    linked = [t for t in tracks if t.get("analysis_available")]
    metric_counts: dict[str, int] = {}
    for track in linked:
        for metric in track.get("measurements", {}):
            metric_counts[metric] = metric_counts.get(metric, 0) + 1

    checks = []
    def add(key: str, label: str, passed: bool, detail: str, severity: str = "warning"):
        checks.append({"key": key, "label": label, "status": "pass" if passed else severity, "detail": detail})

    add("benchmark_tracks_defined", "Benchmark tracks defined", bool(tracks),
        f"{len(tracks)} track records are defined.", "blocker")
    add("reference_coverage", "Reference analyses linked", len([t for t in references if t.get("analysis_available")]) == len(references) and bool(references),
        f"{sum(bool(t.get('analysis_available')) for t in references)} of {len(references)} reference tracks have linked analyses.")
    add("experimental_coverage", "Experimental analysis linked", bool(experimental) and all(t.get("analysis_available") for t in experimental),
        f"{sum(bool(t.get('analysis_available')) for t in experimental)} of {len(experimental)} experimental tracks have linked analyses.")
    add("core_measurements", "Core acoustic measurements available", any(k in metric_counts for k in ("integrated_lufs_ebu_r128", "rms_dbfs", "spectral_centroid_hz_mean")),
        f"{len(metric_counts)} distinct numeric metric types are present across linked analyses.")
    add("trend_sample", "Minimum sample for descriptive trend", len({t.get("year") for t in references if t.get("analysis_available")}) >= 3,
        f"{len({t.get('year') for t in references if t.get('analysis_available')})} distinct reference years have linked analyses; at least 3 are required.")
    metadata_summary = metadata_summary or {}
    add("recording_metadata", "Recording provenance metadata", metadata_summary.get("recordings", 0) > 0,
        f"{metadata_summary.get('recordings', 0)} recording metadata records are documented.")
    add("rights_documentation", "Rights / license documentation", metadata_summary.get("documented_rights", 0) > 0,
        f"{metadata_summary.get('documented_rights', 0)} records have a rights status other than unknown.")

    blockers = sum(x["status"] == "blocker" for x in checks)
    warnings = sum(x["status"] == "warning" for x in checks)
    passed = sum(x["status"] == "pass" for x in checks)
    if blockers:
        overall = "incomplete"
    elif warnings:
        overall = "needs_documentation"
    else:
        overall = "checks_passed"
    return {
        "benchmark_set": report.get("benchmark_set", {}),
        "generated_at": report.get("generated_at"),
        "overall_status": overall,
        "summary": {"checks_total": len(checks), "passed": passed, "warnings": warnings, "blockers": blockers,
                    "tracks_total": len(tracks), "tracks_linked": len(linked), "reference_tracks": len(references),
                    "experimental_tracks": len(experimental), "distinct_metrics": len(metric_counts)},
        "checks": checks,
        "metric_coverage": [{"metric": k, "tracks_with_measurement": v} for k, v in sorted(metric_counts.items())],
        "metadata_summary": metadata_summary,
        "limitations": [
            "This is a transparent completeness checklist, not a certification of scientific validity.",
            "Recording metadata and rights records are counted separately; they are not assumed to belong to a benchmark track unless explicitly linked by the application.",
            "A linked analysis does not by itself establish correct track identity, representative sampling, or measurement validity.",
            "Rights status is documentation supplied by the researcher and is not a legal determination.",
        ],
    }

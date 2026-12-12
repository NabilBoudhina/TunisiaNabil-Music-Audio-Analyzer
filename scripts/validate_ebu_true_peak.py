#!/usr/bin/env python3
"""Validate supplied EBU Tech 3341 true-peak cases 20–23.

The official WAV fixtures are not redistributed by this repository. Supply the
four extracted files explicitly; absent cases are reported as NOT_RUN, never PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import soundfile as sf

from backend.analyzer import true_peak_dbtp

EXPECTED_DBTP = 0.0
LOWER_TOLERANCE_DB = -0.4
UPPER_TOLERANCE_DB = 0.2


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_case(case_number: int, path: str | None) -> dict:
    if case_number not in range(20, 24):
        raise ValueError(f"Unsupported EBU Tech 3341 true-peak case: {case_number}")
    result = {
        "standard": "EBU Tech 3341 v4",
        "case": case_number,
        "expected_dbtp": EXPECTED_DBTP,
        "tolerance_lower_db": LOWER_TOLERANCE_DB,
        "tolerance_upper_db": UPPER_TOLERANCE_DB,
    }
    if not path:
        return {**result, "status": "NOT_RUN", "reason": "No fixture path supplied"}
    audio_path = Path(path)
    if not audio_path.is_file():
        return {**result, "status": "NOT_RUN", "path": str(audio_path),
                "reason": "Fixture file does not exist"}
    try:
        audio, sample_rate = sf.read(audio_path, dtype="float64", always_2d=True)
        if audio.shape[0] == 0 or not np.all(np.isfinite(audio)):
            raise ValueError("Audio is empty or contains non-finite samples")
        if int(sample_rate) != 48000:
            raise ValueError(f"EBU official minimum-requirement fixtures are expected at 48000 Hz; got {sample_rate} Hz")
        if audio.shape[1] != 2:
            raise ValueError(f"EBU Tech 3341 true-peak fixtures must be stereo; got {audio.shape[1]} channels")
        measured = true_peak_dbtp(audio.T)
        difference = measured - EXPECTED_DBTP
        passed = LOWER_TOLERANCE_DB <= difference <= UPPER_TOLERANCE_DB
        return {
            **result,
            "status": "PASS" if passed else "FAIL",
            "path": str(audio_path),
            "sha256": sha256_file(audio_path),
            "sample_rate_hz": int(sample_rate),
            "channels": int(audio.shape[1]),
            "frames": int(audio.shape[0]),
            "duration_seconds": round(audio.shape[0] / sample_rate, 6),
            "measured_dbtp": round(float(measured), 6),
            "difference_db": round(float(difference), 6),
        }
    except Exception as exc:
        return {**result, "status": "ERROR", "path": str(audio_path),
                "reason": f"{type(exc).__name__}: {exc}"}


def build_report(fixtures: dict[int, str | None]) -> dict:
    cases = [validate_case(number, fixtures.get(number)) for number in range(20, 24)]

    # Cases 20–23 are four distinct 4*fs downsampling offsets. Reusing the
    # same file for multiple case slots must never produce four apparent passes.
    seen_hashes: dict[str, int] = {}
    for case in cases:
        # Distinct source files are required even when a measurement fails.
        # Duplicate detection must not depend on the measured pass/fail outcome.
        digest = case.get("sha256")
        if not digest:
            continue
        if digest in seen_hashes:
            previous = seen_hashes[digest]
            case["status"] = "ERROR"
            case["reason"] = (
                f"Fixture content duplicates case {previous}; cases 20–23 "
                "must be supplied as four distinct offset signals"
            )
            case.pop("measured_dbtp", None)
            case.pop("difference_db", None)
        else:
            seen_hashes[digest] = case["case"]

    statuses = [case["status"] for case in cases]
    return {
        "report": "TNMAA EBU Tech 3341 True Peak cases 20–23",
        "status": "PASS" if all(s == "PASS" for s in statuses) else "INCOMPLETE_OR_FAILED",
        "summary": {s: statuses.count(s) for s in ("PASS", "FAIL", "NOT_RUN", "ERROR")},
        "cases": cases,
        "interpretation": (
            "PASS applies only to the supplied fixture and this TNMAA measurement run. "
            "It does not certify complete EBU/ITU compliance."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for number in range(20, 24):
        parser.add_argument(f"--case{number}", help=f"Path to official EBU case {number} WAV")
    parser.add_argument("--json", dest="json_path", help="Write JSON report to this path")
    args = parser.parse_args()
    fixtures = {n: getattr(args, f"case{n}") for n in range(20, 24)}
    report = build_report(fixtures)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.json_path:
        Path(args.json_path).write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())

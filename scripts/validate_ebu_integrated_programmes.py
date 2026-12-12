#!/usr/bin/env python3
"""Validate supplied authentic EBU Tech 3341 integrated-loudness cases 7 and 8.

These are authentic stereo programme fixtures (NLR and WLR), not synthetic
tones. Supply the official extracted WAVs explicitly. Missing files are
reported as NOT_RUN, never PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

CASES = {
    7: {"programme_type": "NLR", "description": "commercial/promo-like programme"},
    8: {"programme_type": "WLR", "description": "movie/drama-like programme"},
}
EXPECTED_LUFS = -23.0
EXPECTED_OFFSET_LU = 0.0
TOLERANCE_LU = 0.1


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_case(case_number: int, path: str | None) -> dict:
    if case_number not in CASES:
        raise ValueError(f"Unsupported EBU Tech 3341 case: {case_number}")
    spec = CASES[case_number]
    base = {
        "standard": "EBU Tech 3341 v4 (2023)",
        "case": case_number,
        "programme_type": spec["programme_type"],
        "description": spec["description"],
        "expected_integrated_lufs": EXPECTED_LUFS,
        "expected_loudness_offset_lu": EXPECTED_OFFSET_LU,
        "tolerance_lu": TOLERANCE_LU,
    }
    if not path:
        return {**base, "status": "NOT_RUN", "reason": "No official fixture path supplied"}
    audio_path = Path(path)
    if not audio_path.is_file():
        return {**base, "status": "NOT_RUN", "path": str(audio_path),
                "reason": "Fixture file does not exist"}
    try:
        audio, sample_rate = sf.read(audio_path, dtype="float64", always_2d=True)
        if audio.shape[0] == 0 or audio.shape[1] != 2:
            raise ValueError("EBU Tech 3341 cases 7 and 8 require stereo programme audio")
        if int(sample_rate) != 48000:
            raise ValueError(f"Official EBU programme fixtures are expected at 48000 Hz; got {sample_rate} Hz")
        if not np.all(np.isfinite(audio)):
            raise ValueError("Audio contains non-finite samples")
        meter = pyln.Meter(int(sample_rate))
        measured = float(meter.integrated_loudness(audio))
        if not np.isfinite(measured):
            raise ValueError("Meter returned a non-finite integrated loudness")
        offset = measured - EXPECTED_LUFS
        passed = abs(measured - EXPECTED_LUFS) <= TOLERANCE_LU
        return {
            **base,
            "status": "PASS" if passed else "FAIL",
            "path": str(audio_path),
            "sha256": sha256_file(audio_path),
            "sample_rate_hz": int(sample_rate),
            "channels": int(audio.shape[1]),
            "frames": int(audio.shape[0]),
            "duration_seconds": round(audio.shape[0] / sample_rate, 6),
            "measured_integrated_lufs": round(measured, 6),
            "measured_loudness_offset_lu": round(offset, 6),
            "difference_lu": round(offset, 6),
        }
    except Exception as exc:
        return {**base, "status": "ERROR", "path": str(audio_path),
                "reason": f"{type(exc).__name__}: {exc}"}


def build_report(fixtures: dict[int, str | None]) -> dict:
    cases = [validate_case(number, fixtures.get(number)) for number in (7, 8)]
    statuses = [item["status"] for item in cases]
    return {
        "report": "TNMAA EBU Tech 3341 authentic programme Integrated Loudness cases 7–8",
        "status": "PASS" if all(value == "PASS" for value in statuses) else "INCOMPLETE_OR_FAILED",
        "summary": {value: statuses.count(value) for value in ("PASS", "FAIL", "NOT_RUN", "ERROR")},
        "cases": cases,
        "interpretation": (
            "PASS applies only to the supplied authentic programme fixture and this TNMAA run. "
            "It does not certify complete EBU/ITU compliance."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case7", help="Path to official EBU NLR programme WAV")
    parser.add_argument("--case8", help="Path to official EBU WLR programme WAV")
    parser.add_argument("--json", dest="json_path", help="Write JSON report to this path")
    args = parser.parse_args()
    report = build_report({7: args.case7, 8: args.case8})
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.json_path:
        Path(args.json_path).write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())

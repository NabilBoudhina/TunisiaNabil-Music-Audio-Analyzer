"""Stable, UI-independent facade over TNMAA's established analysis algorithms.

This layer deliberately delegates to the v0.3.x implementations. It provides a
single import boundary for Desktop, Web and future research integrations without
changing metric calculations or scientific interpretation.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any

from backend.analyzer import analyze_audio
from backend.advanced import analyze_advanced, comparison
from backend.vocal_melody import analyze_vocal_stem

ENGINE_VERSION = "0.4.0"


def analyze_file(path: str | Path, file_name: str | None = None, *, advanced: bool = True) -> dict[str, Any]:
    audio_path = str(path)
    display_name = file_name or Path(audio_path).name
    result = analyze_audio(audio_path, display_name)
    if advanced:
        try:
            result["advanced"] = analyze_advanced(audio_path)
        except Exception as exc:  # Preserve core results if optional advanced analysis fails.
            result["advanced_error"] = str(exc)
    return result


def analyze_vocal_file(path: str | Path) -> dict[str, Any]:
    return analyze_vocal_stem(str(path))


def compare_results(reference: dict[str, Any], experimental: dict[str, Any]) -> dict[str, Any]:
    return comparison(reference, experimental)


def capabilities() -> dict[str, Any]:
    return {
        "engine_version": ENGINE_VERSION,
        "core_analysis": True,
        "advanced_analysis": True,
        "vocal_melody_analysis": True,
        "descriptive_comparison": True,
        "algorithms_reused_from": "TNMAA v0.3.x",
    }

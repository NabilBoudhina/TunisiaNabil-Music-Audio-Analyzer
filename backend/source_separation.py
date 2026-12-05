"""Optional, auditable audio source separation using the locally installed Demucs package.

Separation is an estimate, not ground truth. The module does not download models,
install packages, or execute shell commands. The caller must explicitly request it.
"""
from __future__ import annotations
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_MODELS = {"htdemucs", "htdemucs_ft", "htdemucs_6s"}
EXPECTED_STEMS = {"vocals", "drums", "bass", "other", "guitar", "piano"}

def demucs_available() -> bool:
    return importlib.util.find_spec("demucs") is not None


def model_weights_cached(model: str) -> bool:
    """Return True only when every checkpoint required by a model is already cached."""
    model = validate_model(model)
    if not demucs_available():
        return False
    try:
        import demucs.pretrained as pretrained
        import torch
        import yaml
        model_yaml = pretrained.REMOTE_ROOT / f"{model}.yaml"
        if not model_yaml.is_file():
            return False
        config = yaml.safe_load(model_yaml.read_text(encoding="utf-8"))
        remote_files = pretrained._parse_remote_files(pretrained.REMOTE_ROOT / "files.txt")
        checkpoint_dir = Path(torch.hub.get_dir()) / "checkpoints"
        required = []
        for signature in config.get("models", []):
            if signature not in remote_files:
                return False
            required.append(checkpoint_dir / Path(remote_files[signature]).name)
        return bool(required) and all(path.is_file() and path.stat().st_size > 0 for path in required)
    except Exception:
        return False

def safe_track_name(filename: str) -> str:
    stem = Path(filename or "audio").stem
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
    return (cleaned or "audio")[:80]

def validate_model(model: str) -> str:
    value = (model or "htdemucs").strip()
    if value not in ALLOWED_MODELS:
        raise ValueError(f"Unsupported Demucs model. Choose one of: {', '.join(sorted(ALLOWED_MODELS))}.")
    return value

def separate_audio(input_path: str | Path, output_dir: str | Path, model: str = "htdemucs", timeout_s: int = 1800) -> dict:
    """Run Demucs in-process environment through a fixed argument vector (no shell)."""
    model = validate_model(model)
    source = Path(input_path).resolve()
    out = Path(output_dir).resolve()
    if not source.is_file() or source.stat().st_size == 0:
        raise ValueError("Source audio file is missing or empty.")
    if not demucs_available():
        raise RuntimeError("Demucs is not installed. Install the optional source-separation requirements first.")
    if not model_weights_cached(model):
        raise RuntimeError(f"Pretrained weights for {model} are not already cached. TNMAA will not download model weights; prepare the checkpoint locally first.")
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "demucs", "-n", model, "--out", str(out), str(source)]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=timeout_s, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Demucs timed out after {timeout_s} seconds.") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "Demucs failed")[-3000:]
        raise RuntimeError(detail)
    track_dir = out / model / safe_track_name(source.name)
    # Demucs generally uses the input basename; resolve a single produced folder if needed.
    if not track_dir.exists():
        candidates = [p for p in (out / model).iterdir() if p.is_dir()] if (out / model).exists() else []
        if len(candidates) == 1:
            track_dir = candidates[0]
    stems = {}
    if track_dir.exists():
        for path in sorted(track_dir.glob("*.wav")):
            key = path.stem.lower()
            if key in EXPECTED_STEMS and path.is_file() and path.stat().st_size > 44:
                stems[key] = path
    if not stems:
        raise RuntimeError("Demucs completed but no recognized WAV stems were found in its output.")
    return {
        "model": model,
        "track_dir": str(track_dir),
        "stems": stems,
        "stdout_tail": (completed.stdout or "")[-1200:],
        "stderr_tail": (completed.stderr or "")[-1200:],
    }

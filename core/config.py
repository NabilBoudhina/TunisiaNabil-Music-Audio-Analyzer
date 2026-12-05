"""Central application paths and runtime configuration for TNMAA."""
from __future__ import annotations
import os
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APP_ROOT.parent
DATA_DIR = Path(os.environ.get("TNMAA_DATA_DIR", APP_ROOT / "data")).expanduser().resolve()
DATABASE_PATH = Path(os.environ.get("TNMAA_DATABASE_PATH", DATA_DIR / "analysis.sqlite3")).expanduser().resolve()
FRONTEND_DIR = APP_ROOT / "frontend"
APP_NAME = "TunisiaNabil Music Audio Analyzer"
APP_VERSION = "1.5.0"
API_PREFIX = "/api"
ALLOWED_AUDIO_EXTENSIONS = frozenset({".mp3", ".wav", ".flac", ".ogg", ".m4a"})
MAX_BATCH_FILES = int(os.environ.get("TNMAA_MAX_BATCH_FILES", "12"))


def ensure_runtime_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

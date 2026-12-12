"""Central application paths and runtime configuration for TNMAA."""
from __future__ import annotations
import os
from pathlib import Path
from urllib.parse import urlsplit

APP_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APP_ROOT.parent
DATA_DIR = Path(os.environ.get("TNMAA_DATA_DIR", APP_ROOT / "data")).expanduser().resolve()
DATABASE_PATH = Path(os.environ.get("TNMAA_DATABASE_PATH", DATA_DIR / "analysis.sqlite3")).expanduser().resolve()
FRONTEND_DIR = APP_ROOT / "frontend"
APP_NAME = "TunisiaNabil Music Audio Analyzer"
APP_VERSION = "1.6.1"
API_PREFIX = "/api"
ALLOWED_AUDIO_EXTENSIONS = frozenset({".mp3", ".wav", ".flac", ".ogg", ".m4a"})
MAX_BATCH_FILES = int(os.environ.get("TNMAA_MAX_BATCH_FILES", "12"))


def parse_allowed_origins(raw: str | None) -> list[str]:
    """Parse explicit browser origins; wildcard, paths, credentials and opaque origins are rejected."""
    if not raw or not raw.strip():
        return []
    origins: list[str] = []
    for item in raw.split(","):
        origin = item.strip().rstrip("/")
        if not origin:
            continue
        parsed = urlsplit(origin)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc:
            raise ValueError(f"Invalid TNMAA_ALLOWED_ORIGINS entry: {item!r}")
        if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            raise ValueError(f"Expected an origin without path or credentials: {item!r}")
        if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Non-local TNMAA browser origins must use HTTPS")
        if origin == "*" or "*" in origin:
            raise ValueError("Wildcard CORS origins are not allowed")
        if origin not in origins:
            origins.append(origin)
    return origins


CORS_ALLOWED_ORIGINS = parse_allowed_origins(os.environ.get("TNMAA_ALLOWED_ORIGINS"))


def ensure_runtime_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

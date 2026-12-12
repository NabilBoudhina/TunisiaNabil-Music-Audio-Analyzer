"""Portable, integrity-checked SQLite backup helpers for TNMAA.

Backups use SQLite's online backup API so a live database can be copied safely.
A JSON manifest records the database digest and basic provenance. Restores are
verified into a temporary sibling file before replacing the requested target.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MANIFEST_SUFFIX = ".manifest.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _integrity_check(path: Path) -> None:
    with sqlite3.connect(str(path)) as connection:
        result = connection.execute("PRAGMA integrity_check").fetchone()
    if not result or result[0] != "ok":
        raise ValueError(f"SQLite integrity check failed: {result[0] if result else 'no result'}")


def create_backup(database_path: str | Path, backup_path: str | Path) -> dict[str, Any]:
    """Create a consistent SQLite backup and a SHA-256 manifest.

    The backup destination must not already exist; this prevents accidental
    replacement of a previous recovery point.
    """
    source = Path(database_path).expanduser().resolve()
    destination = Path(backup_path).expanduser().resolve()
    manifest_path = Path(str(destination) + MANIFEST_SUFFIX)
    if not source.is_file():
        raise FileNotFoundError(f"Database not found: {source}")
    if destination.exists() or manifest_path.exists():
        raise FileExistsError("Backup or manifest already exists; choose a new destination.")
    destination.parent.mkdir(parents=True, exist_ok=True)

    fd, temporary_name = tempfile.mkstemp(prefix=destination.name + ".", suffix=".tmp", dir=destination.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        with sqlite3.connect(str(source), timeout=30) as source_db:
            with sqlite3.connect(str(temporary), timeout=30) as backup_db:
                source_db.backup(backup_db)
        _integrity_check(temporary)
        digest = _sha256(temporary)
        os.replace(temporary, destination)
        manifest = {
            "format": "tnmaa-sqlite-backup-v1",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "database_sha256": digest,
            "database_bytes": destination.stat().st_size,
        }
        manifest_tmp = Path(str(manifest_path) + ".tmp")
        try:
            manifest_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(manifest_tmp, manifest_path)
        finally:
            if manifest_tmp.exists():
                manifest_tmp.unlink()
        return {"backup_path": str(destination), "manifest_path": str(manifest_path), **manifest}
    finally:
        if temporary.exists():
            temporary.unlink()


def verify_backup(backup_path: str | Path) -> dict[str, Any]:
    """Verify manifest digest and SQLite integrity without modifying the backup."""
    backup = Path(backup_path).expanduser().resolve()
    manifest_path = Path(str(backup) + MANIFEST_SUFFIX)
    if not backup.is_file() or not manifest_path.is_file():
        raise FileNotFoundError("Backup database or its manifest is missing.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "tnmaa-sqlite-backup-v1":
        raise ValueError("Unsupported backup manifest format.")
    actual = _sha256(backup)
    if actual != manifest.get("database_sha256"):
        raise ValueError("Backup SHA-256 does not match its manifest.")
    _integrity_check(backup)
    return {"valid": True, "database_sha256": actual, "database_bytes": backup.stat().st_size}


def restore_backup(backup_path: str | Path, target_path: str | Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Restore a verified backup atomically; refuse to overwrite by default."""
    backup = Path(backup_path).expanduser().resolve()
    target = Path(target_path).expanduser().resolve()
    verify_backup(backup)
    if target.exists() and not overwrite:
        raise FileExistsError("Restore target already exists; pass overwrite=True to replace it.")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".restore", dir=target.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        with sqlite3.connect(str(backup), timeout=30) as source_db:
            with sqlite3.connect(str(temporary), timeout=30) as target_db:
                source_db.backup(target_db)
        _integrity_check(temporary)
        os.replace(temporary, target)
        return {"restored": True, "target_path": str(target), "database_sha256": _sha256(target)}
    finally:
        if temporary.exists():
            temporary.unlink()

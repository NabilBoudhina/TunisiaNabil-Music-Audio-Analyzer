"""Back up, validate and explicitly apply TNMAA identity migrations.

Dry-run is the default. This tool never claims legacy records for a new user.
Use --apply only after verifying the generated backup and restore procedure.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.migrations.v1_7_0_google_identity import upgrade as upgrade_identity
from backend.migrations.v1_7_1_oidc_login_attempts import upgrade as upgrade_oidc


def _table_counts(connection: sqlite3.Connection) -> dict[str, int]:
    tables = [row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]
    return {table: int(connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]) for table in tables}


def _integrity(connection: sqlite3.Connection) -> list[str]:
    return [row[0] for row in connection.execute("PRAGMA integrity_check")]


def migrate_database(database_path: str | Path, backup_dir: str | Path, *, apply: bool = False) -> dict[str, Any]:
    source = Path(database_path).expanduser().resolve()
    destination = Path(backup_dir).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Database file not found: {source}")
    with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as original:
        before_integrity = _integrity(original)
        if before_integrity != ["ok"]:
            raise RuntimeError(f"Source database failed integrity_check: {before_integrity}")
        before_counts = _table_counts(original)
        if original.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Source database has foreign-key violations; migration refused")
    report: dict[str, Any] = {
        "database": str(source),
        "mode": "apply" if apply else "dry-run",
        "integrity_before": before_integrity,
        "table_counts_before": before_counts,
        "legacy_data_policy": "existing owner_user_id values remain NULL; no automatic claim",
    }
    if not apply:
        report["migration_applied"] = False
        return report

    destination.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = destination / f"{source.stem}.pre-identity-{stamp}{source.suffix or '.sqlite3'}"
    if backup.exists() or backup == source:
        raise FileExistsError("Backup destination is not safe")
    with sqlite3.connect(str(source)) as original, sqlite3.connect(str(backup)) as target:
        original.backup(target)
        target.commit()
    with sqlite3.connect(f"file:{backup}?mode=ro", uri=True) as backup_db:
        if _integrity(backup_db) != ["ok"]:
            backup.unlink(missing_ok=True)
            raise RuntimeError("Backup verification failed")

    try:
        with sqlite3.connect(str(source)) as connection:
            connection.execute("PRAGMA foreign_keys=ON")
            identity_result = upgrade_identity(connection)
            oidc_result = upgrade_oidc(connection)
            connection.commit()
            after_integrity = _integrity(connection)
            fk_issues = connection.execute("PRAGMA foreign_key_check").fetchall()
            after_counts = _table_counts(connection)
            if after_integrity != ["ok"] or fk_issues:
                raise RuntimeError("Post-migration integrity validation failed")
            for table, count in before_counts.items():
                if table == "schema_migrations":
                    continue
                if after_counts.get(table) != count:
                    raise RuntimeError(f"Row count changed unexpectedly in table {table}")
    except Exception:
        with sqlite3.connect(str(backup)) as backup_db, sqlite3.connect(str(source)) as target:
            backup_db.backup(target)
            target.commit()
        raise

    report.update({
        "migration_applied": True,
        "backup": str(backup),
        "backup_integrity": "ok",
        "identity_migration": identity_result,
        "oidc_migration": oidc_result,
        "integrity_after": after_integrity,
        "table_counts_after": after_counts,
        "legacy_rows_claimed": 0,
    })
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--backup-dir", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    print(json.dumps(migrate_database(args.database, args.backup_dir, apply=args.apply), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

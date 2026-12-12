# TNMAA Stage 29 — Storage Reliability

## Scope

Stage 29 introduces reusable, integrity-checked SQLite backup and restore primitives.
It does not enable scheduled backups, create a persistent Render disk, migrate the
application to PostgreSQL, or change the audio-analysis pipeline.

## Module

`core/storage_backup.py` exposes:

- `create_backup(database_path, backup_path)`: create a consistent SQLite copy
  using SQLite's online backup API, run `PRAGMA integrity_check`, and write a
  SHA-256 manifest beside the backup.
- `verify_backup(backup_path)`: check the manifest format, digest, and SQLite
  integrity without modifying the backup.
- `restore_backup(backup_path, target_path, overwrite=False)`: verify first,
  restore to a temporary sibling file, check integrity, and atomically replace
  the target. Existing targets are refused unless `overwrite=True`.

The manifest is named by appending `.manifest.json` to the backup filename.

## Example

```python
from core.config import DATABASE_PATH
from core.storage_backup import create_backup, verify_backup, restore_backup

backup = "/safe/external/location/tnmaa-2026-12-12.sqlite3"
create_backup(DATABASE_PATH, backup)
print(verify_backup(backup))

# Restore only to a deliberately selected target:
restore_backup(backup, "/safe/external/location/restore-test.sqlite3")
```

## Operational constraints

1. Backups must be copied to storage that survives service replacement. A backup
   written only inside a Render Free service's ephemeral filesystem is not a
   durable recovery point.
2. Keep backup and manifest together. A missing manifest causes verification to
   fail closed.
3. Store recovery copies outside the service and preferably outside the same
   failure domain. Do not commit audio files, databases, manifests, or backup
   archives to Git.
4. Protect backups as research data. Restrict access and define retention before
   enabling automated backup jobs.
5. Test restoration to a separate target before any production recovery. Do not
   overwrite the live database as part of routine verification.
6. The helper is SQLite-specific. It is a stepping stone for portability, not a
   database abstraction layer or a PostgreSQL migration.

## Verification

The automated tests cover a backup/restore round trip, refusal to replace an
existing backup, SHA-256 tamper detection, and refusal to overwrite an existing
restore target. The full repository test suite passed in GitHub Actions on
2026-12-12: 127 passed, 0 failed, 5 warnings.

## Remaining work

- Add a documented, operator-triggered backup/restore procedure for deployment.
- Decide on a durable external storage target and retention policy.
- Add a tested storage abstraction before introducing PostgreSQL.
- Add restore drills and operational monitoring.
- Enable scheduled backups only after durable storage and access controls exist.

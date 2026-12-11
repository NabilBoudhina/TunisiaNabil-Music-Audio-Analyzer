"""SQLite leases prevent duplicate TNMAA background workers."""
from __future__ import annotations
import sqlite3
from datetime import datetime,timedelta,timezone
from pathlib import Path
def _now(): return datetime.now(timezone.utc)
def ensure_lease_columns(db_path: str | Path):
    with sqlite3.connect(db_path,timeout=30) as c:
        cols={r[1] for r in c.execute("PRAGMA table_info(analysis_jobs)")}
        if "worker_owner" not in cols: c.execute("ALTER TABLE analysis_jobs ADD COLUMN worker_owner TEXT NOT NULL DEFAULT ''")
        if "worker_lease_until" not in cols: c.execute("ALTER TABLE analysis_jobs ADD COLUMN worker_lease_until TEXT NOT NULL DEFAULT ''")
        if "fencing_token" not in cols: c.execute("ALTER TABLE analysis_jobs ADD COLUMN fencing_token INTEGER NOT NULL DEFAULT 0")
def claim_job_fenced(db_path: str | Path,job_id: str,owner: str,lease_seconds: int=60):
    now=_now(); until=(now+timedelta(seconds=lease_seconds)).isoformat()
    with sqlite3.connect(db_path,timeout=30,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT status,worker_lease_until,fencing_token FROM analysis_jobs WHERE id=?",(job_id,)).fetchone()
        if row is None: c.execute("ROLLBACK"); return None
        status,lease,old=row; expired=status=="running" and (not lease or lease<=now.isoformat())
        if status not in ("queued","retryable") and not expired: c.execute("ROLLBACK"); return None
        token=int(old or 0)+1
        cur=c.execute("UPDATE analysis_jobs SET status='running',worker_owner=?,worker_lease_until=?,fencing_token=?,updated_at=? WHERE id=? AND (status IN ('queued','retryable') OR (status='running' AND (worker_lease_until='' OR worker_lease_until<=?)))",(owner,until,token,now.isoformat(),job_id,now.isoformat()))
        c.execute("COMMIT")
        return token if cur.rowcount==1 else None
def renew_lease(db_path,job_id,owner,lease_seconds=60):
    now=_now(); until=(now+timedelta(seconds=lease_seconds)).isoformat()
    with sqlite3.connect(db_path,timeout=30) as c:
        cur=c.execute("UPDATE analysis_jobs SET worker_lease_until=?,updated_at=? WHERE id=? AND status='running' AND worker_owner=?",(until,now.isoformat(),job_id,owner))
        return cur.rowcount==1
def release_lease(db_path,job_id,owner):
    with sqlite3.connect(db_path,timeout=30) as c: c.execute("UPDATE analysis_jobs SET worker_owner='',worker_lease_until='' WHERE id=? AND worker_owner=?",(job_id,owner))

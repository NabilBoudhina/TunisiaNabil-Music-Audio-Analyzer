"""Disposable checkpoint-aware TNMAA audio analysis worker."""
from __future__ import annotations
import argparse,hashlib,json,os,sqlite3,tempfile
from datetime import datetime,timezone
from pathlib import Path
from core.config import DATABASE_PATH
from backend.job_claims import ensure_lease_columns
from backend.ownership import require_owner_column, OwnershipSchemaUnavailable
def now(): return datetime.now(timezone.utc).isoformat()
def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()
def db():
    ensure_lease_columns(DATABASE_PATH)
    c=sqlite3.connect(DATABASE_PATH,timeout=30); c.row_factory=sqlite3.Row; return c
def atomic_json(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=path.name+".",suffix=".tmp",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def finalize(job_id,file_name,result,token,expected_owner_user_id=None):
    with db() as c:
        row=c.execute("SELECT * FROM analysis_jobs WHERE id=?",(job_id,)).fetchone()
        if not row: raise RuntimeError("Unknown analysis job")
        if row["status"]=="completed" and row["result_analysis_id"] is not None: return row["result_analysis_id"]
        if int(row["fencing_token"] or 0)!=int(token): raise RuntimeError("Worker lost job ownership")
        owner_user_id = row["owner_user_id"] if "owner_user_id" in row.keys() else None
        if owner_user_id != expected_owner_user_id:
            raise RuntimeError("Analysis job owner changed before result finalization")
        if owner_user_id:
            try:
                require_owner_column(c, "analyses")
            except OwnershipSchemaUnavailable as exc:
                raise RuntimeError("Analysis ownership schema unavailable; refusing to save an unowned result") from exc
            cur=c.execute("INSERT INTO analyses(created_at,file_name,result_json,owner_user_id) VALUES(?,?,?,?)",(now(),file_name,json.dumps(result,ensure_ascii=False),owner_user_id))
        else:
            cur=c.execute("INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)",(now(),file_name,json.dumps(result,ensure_ascii=False)))
        aid=cur.lastrowid
        changed=c.execute("UPDATE analysis_jobs SET status='completed',result_analysis_id=?,last_error='',updated_at=? WHERE id=? AND status='running' AND fencing_token=?",(aid,now(),job_id,int(token)))
        if changed.rowcount!=1:
            c.execute("DELETE FROM analyses WHERE id=?",(aid,))
            raise RuntimeError("Worker lost ownership during result finalization")
        return aid
def run(job_id,token):
    with db() as c: job=c.execute("SELECT * FROM analysis_jobs WHERE id=?",(job_id,)).fetchone()
    if not job: raise RuntimeError("Unknown analysis job")
    src=Path(job["source_path"]); checkpoint=Path(job["checkpoint_path"])
    if not src.is_file() or digest(src)!=job["source_sha256"]: raise RuntimeError("Source audio missing or SHA-256 mismatch")
    options={"advanced":bool(job["advanced"])}
    options_hash=hashlib.sha256(json.dumps(options,sort_keys=True).encode()).hexdigest()
    try:
        saved=json.loads(checkpoint.read_text(encoding="utf-8"))
        stages=saved.get("stages",{}) if saved.get("source_sha256")==job["source_sha256"] and saved.get("options_sha256")==options_hash else {}
    except Exception: stages={}
    owner_user_id = job["owner_user_id"] if "owner_user_id" in job.keys() else None
    def assert_owner():
        with db() as c:
            row=c.execute("SELECT * FROM analysis_jobs WHERE id=?",(job_id,)).fetchone()
            current_owner = row["owner_user_id"] if row is not None and "owner_user_id" in row.keys() else None
        if not row or row["status"]!="running" or int(row["fencing_token"] or 0)!=int(token):
            raise RuntimeError("Worker lost ownership; refusing checkpoint")
        if current_owner != owner_user_id:
            raise RuntimeError("Analysis job owner changed; refusing checkpoint")
    from backend.memory_guard import analysis_stage
    if "core" not in stages:
        from backend.analyzer import analyze_audio
        with analysis_stage("core_audio_worker"): stages["core"]=analyze_audio(str(src),job["file_name"])
        assert_owner(); atomic_json(checkpoint,{"source_sha256":job["source_sha256"],"options_sha256":options_hash,"stages":stages})
    result=dict(stages["core"])
    if options["advanced"]:
        if "advanced" not in stages and "advanced_error" not in stages:
            try:
                from backend.advanced import analyze_advanced
                with analysis_stage("advanced_audio_worker"): stages["advanced"]=analyze_advanced(str(src))
            except Exception as exc: stages["advanced_error"]=str(exc)
            assert_owner(); atomic_json(checkpoint,{"source_sha256":job["source_sha256"],"options_sha256":options_hash,"stages":stages})
        if "musicology" not in stages and "musicology_error" not in stages:
            try:
                from backend.musicology import analyze_maqam_profile
                with analysis_stage("maqam_audio_worker"): stages["musicology"]=analyze_maqam_profile(str(src))
            except Exception as exc: stages["musicology_error"]=str(exc)
            assert_owner(); atomic_json(checkpoint,{"source_sha256":job["source_sha256"],"options_sha256":options_hash,"stages":stages})
    for key in ("advanced","advanced_error","musicology","musicology_error"):
        if key in stages: result[key]=stages[key]
    assert_owner()
    return finalize(job_id,job["file_name"],result,token,owner_user_id)
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("job_id"); parser.add_argument("--fencing-token",type=int,required=True)
    args=parser.parse_args()
    try: run(args.job_id,args.fencing_token)
    except BaseException as exc:
        try:
            with db() as c: c.execute("UPDATE analysis_jobs SET status='retryable',last_error=?,updated_at=? WHERE id=? AND status='running' AND fencing_token=?",(str(exc),now(),args.job_id,args.fencing_token))
        except Exception: pass
        raise

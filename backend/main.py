from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import shutil, tempfile, os, sqlite3, json, io, csv, math, statistics, re
from datetime import datetime, timezone
from .analyzer import analyze_audio
from .comparative_analysis import build_relative_comparison
from .advanced import analyze_advanced, comparison
from .vocal_melody import analyze_vocal_stem
from .reports import build_analysis_pdf, build_project_pdf, _flatten_metrics
from .benchmark_reports import build_benchmark_pdf
from .research_readiness import build_research_readiness
from .youtube_analytics import normalize_snapshot, parse_youtube_csv, pearson
from .youtube_ads import parse_ads_csv, normalize_ad_row, aggregate_phase
from .youtube_impact import parse_traffic_csv, summarize_sources
from .youtube_retention import parse_retention_csv, analyze_retention_points
from .youtube_structure_retention import parse_music_sections_csv, analyze_structure_retention
from .statistics import analyze_statistics
from .musicology import analyze_maqam_profile, analyze_melodic_modal_timeline
from .melody_research import intervals_from_note_events, detect_jins_candidates, compare_melodic_contours
from .intelligent_music import analyze_intelligent_music, analyze_ornamentation_events, analyze_rhythm_pattern
from .timbre_dataset import extract_timbre_segment_features
from .instrument_ml import dataset_readiness, evaluate_nearest_centroid, evaluate_repeated_grouped_holdout, evaluate_model_comparison, evaluate_external_dataset
from .dataset_quality import annotation_quality_report, pairwise_annotator_agreement, VALID_REVIEW_STATUSES
from .multilabel_instruments import multilabel_readiness, evaluate_multilabel_baseline
from .source_separation import demucs_available, separate_audio, validate_model, model_weights_cached, ALLOWED_MODELS
import hashlib
import uuid
import asyncio, socket, logging, urllib.request, urllib.parse, secrets
from .worker_supervisor import run_worker_with_retries, default_worker_command
from .job_claims import claim_job_fenced, ensure_lease_columns, renew_lease, release_lease
logger=logging.getLogger('tnmaa.api')
from core.config import APP_NAME, APP_VERSION, DATABASE_PATH, DATA_DIR, CORS_ALLOWED_ORIGINS

ROOT=Path(__file__).resolve().parent.parent
DB=DATABASE_PATH; DB.parent.mkdir(parents=True, exist_ok=True)
app=FastAPI(title=APP_NAME,version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PATCH', 'DELETE', 'OPTIONS'],
    allow_headers=['Content-Type', 'Authorization', 'X-CSRF-Token'],
)
ALLOWED={'.mp3','.wav','.flac','.ogg','.m4a'}
MAX_AUDIO_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_AUDIO_BATCH_FILES = 28
MAX_AUDIO_BATCH_UPLOAD_BYTES = 120 * 1024 * 1024
# Keep heavyweight Demucs work off the ASGI event loop and serialize it on small instances.
SOURCE_SEPARATION_SEMAPHORE = asyncio.Semaphore(1)

# Keep memory-intensive musicology analyses off the ASGI event loop and bounded.
MUSIC_ANALYSIS_SEMAPHORE = asyncio.Semaphore(1)


async def _run_music_analysis(function, *args, **kwargs):
    try:
        await asyncio.wait_for(MUSIC_ANALYSIS_SEMAPHORE.acquire(), timeout=0.25)
    except asyncio.TimeoutError:
        raise HTTPException(503, "Music analysis is busy. Please retry when the current job finishes.")
    try:
        return await asyncio.to_thread(function, *args, **kwargs)
    finally:
        MUSIC_ANALYSIS_SEMAPHORE.release()


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Hash a file incrementally so large audio stems are not loaded into RAM."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _uploaded_size(upload: UploadFile) -> int:
    """Return the buffered upload size without changing its read position."""
    stream = upload.file
    position = stream.tell()
    try:
        stream.seek(0, os.SEEK_END)
        return int(stream.tell())
    finally:
        stream.seek(position)

async def _limited_temp_upload(upload: UploadFile, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        destination = Path(tmp.name)
    try:
        await _write_upload_limited(upload, destination)
        return str(destination)
    except Exception:
        destination.unlink(missing_ok=True)
        raise


async def _write_upload_limited(upload: UploadFile, destination: Path) -> tuple[int, str]:
    """Stream an audio upload to disk with a hard 20 MiB ceiling."""
    total = 0
    digest = hashlib.sha256()
    try:
        with destination.open("wb") as output:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_AUDIO_UPLOAD_BYTES:
                    raise HTTPException(413, "Audio file exceeds the 20 MB upload limit")
                digest.update(chunk)
                output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        if total == 0:
            raise HTTPException(400, "Audio file is empty")
        return total, digest.hexdigest()
    except Exception:
        destination.unlink(missing_ok=True)
        raise


from core.database import SQLiteDatabase
from .auth_routes import router as auth_router

app.include_router(auth_router)

@app.middleware("http")
async def enforce_authenticated_api_access(request, call_next):
    """Opt-in global API gate; enable with TNMAA_ENFORCE_AUTH=1 after migration."""
    if os.environ.get("TNMAA_ENFORCE_AUTH", "").strip().lower() not in {"1", "true", "yes"}:
        return await call_next(request)
    path = request.url.path
    if not path.startswith("/api/") or path == "/api/health" or path.startswith("/api/auth/") or request.method == "OPTIONS":
        return await call_next(request)
    from fastapi.responses import JSONResponse
    from .auth_routes import resolve_current_user
    from fastapi import HTTPException
    try:
        user = resolve_current_user(request)
    except HTTPException as exc:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_cookie = request.cookies.get("tnmaa_csrf", "")
        csrf_header = request.headers.get("x-csrf-token", "")
        origin = request.headers.get("origin", "")
        if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
            return JSONResponse({"detail": "CSRF validation failed"}, status_code=403)
        if origin:
            from urllib.parse import urlsplit
            parsed = urlsplit(origin)
            if parsed.scheme != "https" or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
                return JSONResponse({"detail": "Invalid request origin"}, status_code=403)
    request.state.user = user
    return await call_next(request)


def conn():
 # Resolve DB at call time so tests and runtime overrides remain effective.
 return SQLiteDatabase(DB).connect()

def _request_owner(request: Request | None) -> str | None:
 # Direct-call compatibility for unit tests and internal helpers.
 if request is None:
  return None
 # Legacy single-workspace mode remains available until auth rollout is enabled.
 user = getattr(request.state, "user", None)
 if not isinstance(user, dict):
  return None
 owner = user.get("user_id")
 return owner if isinstance(owner, str) and owner else None

def init_db():
 with conn() as c:
  # Legacy analysis storage is intentionally retained without alteration.
  c.execute('CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, file_name TEXT NOT NULL, result_json TEXT NOT NULL)')
  c.execute("""CREATE TABLE IF NOT EXISTS analysis_jobs (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, file_name TEXT NOT NULL, source_path TEXT NOT NULL, source_sha256 TEXT NOT NULL, checkpoint_path TEXT NOT NULL, advanced INTEGER NOT NULL DEFAULT 1, status TEXT NOT NULL CHECK(status IN ('queued','running','retryable','completed','failed')), attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT NOT NULL DEFAULT '', result_analysis_id INTEGER)""")
  c.execute('CREATE INDEX IF NOT EXISTS idx_analysis_jobs_status ON analysis_jobs(status,created_at)')
  ensure_lease_columns(DB)
  c.execute("""CREATE TABLE IF NOT EXISTS source_separation_jobs (
    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, source_file_name TEXT NOT NULL,
    source_sha256 TEXT NOT NULL, model_name TEXT NOT NULL, status TEXT NOT NULL
      CHECK(status IN ('completed','failed')),
    output_dir TEXT NOT NULL, stems_json TEXT NOT NULL DEFAULT '{}',
    log_text TEXT NOT NULL DEFAULT '', separation_note TEXT NOT NULL DEFAULT ''
  )""")
  c.execute("""CREATE TABLE IF NOT EXISTS source_stem_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL REFERENCES source_separation_jobs(id) ON DELETE CASCADE,
    stem_name TEXT NOT NULL, stem_sha256 TEXT NOT NULL, analyzed_at TEXT NOT NULL,
    result_json TEXT NOT NULL, UNIQUE(job_id,stem_name)
  )""")
  c.execute("""CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS project_analyses (project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE, analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE, added_at TEXT NOT NULL, PRIMARY KEY(project_id, analysis_id))""")
  c.execute("""CREATE TABLE IF NOT EXISTS analysis_sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE, title TEXT NOT NULL, purpose TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', analysis_ids_json TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS benchmark_sets (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS benchmark_tracks (id INTEGER PRIMARY KEY AUTOINCREMENT, benchmark_set_id INTEGER NOT NULL REFERENCES benchmark_sets(id) ON DELETE CASCADE, year INTEGER NOT NULL, title TEXT NOT NULL, artist TEXT NOT NULL DEFAULT '', role TEXT NOT NULL CHECK(role IN ('reference','experimental')), declared_domain TEXT NOT NULL DEFAULT '', linked_analysis_id INTEGER REFERENCES analyses(id) ON DELETE SET NULL, notes TEXT NOT NULL DEFAULT '', UNIQUE(benchmark_set_id, year, title))""")
  c.execute("""CREATE TABLE IF NOT EXISTS timbre_dataset_annotations (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, file_name TEXT NOT NULL, file_sha256 TEXT NOT NULL, start_s REAL NOT NULL, end_s REAL NOT NULL, instrument_family TEXT NOT NULL, instrument_label TEXT NOT NULL DEFAULT '', annotator TEXT NOT NULL DEFAULT '', annotation_source TEXT NOT NULL DEFAULT 'human-listening', notes TEXT NOT NULL DEFAULT '', feature_json TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS timbre_annotation_reviews (annotation_id INTEGER PRIMARY KEY REFERENCES timbre_dataset_annotations(id) ON DELETE CASCADE, status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','rejected')), reviewer TEXT NOT NULL DEFAULT '', review_note TEXT NOT NULL DEFAULT '', reviewed_at TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS multi_instrument_presence_labels (id INTEGER PRIMARY KEY AUTOINCREMENT, annotation_id INTEGER NOT NULL REFERENCES timbre_dataset_annotations(id) ON DELETE CASCADE, instrument_label TEXT NOT NULL, confidence REAL NOT NULL DEFAULT 1.0 CHECK(confidence >= 0 AND confidence <= 1), annotator TEXT NOT NULL DEFAULT '', evidence_note TEXT NOT NULL DEFAULT '', review_status TEXT NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','accepted','rejected')), reviewer TEXT NOT NULL DEFAULT '', review_note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, reviewed_at TEXT NOT NULL DEFAULT '', UNIQUE(annotation_id,instrument_label))""")
  # Recording-level cultural, stylistic and rights provenance; separate from instrument labels.
  # YouTube Studio metrics are dated snapshots, separate from audio analyses.
  c.execute("""CREATE TABLE IF NOT EXISTS youtube_videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL UNIQUE,
    benchmark_track_id INTEGER UNIQUE REFERENCES benchmark_tracks(id) ON DELETE SET NULL,
    video_title TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
  )""")
  c.execute("""CREATE TABLE IF NOT EXISTS youtube_metric_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL REFERENCES youtube_videos(video_id) ON DELETE CASCADE,
    snapshot_date TEXT NOT NULL, views REAL, impressions REAL, impressions_ctr_pct REAL,
    watch_time_hours REAL, average_view_duration_seconds REAL, average_percentage_viewed REAL,
    likes REAL, comments REAL, shares REAL, subscribers_gained REAL,
    data_source TEXT NOT NULL DEFAULT 'manual', source_file_name TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL, UNIQUE(video_id,snapshot_date)
  )""")
  # Paid campaign rows are deliberately separate from YouTube Studio snapshots.
  c.execute("""CREATE TABLE IF NOT EXISTS youtube_ad_campaign_daily (
    id INTEGER PRIMARY KEY AUTOINCREMENT, campaign_id TEXT NOT NULL, campaign_name TEXT NOT NULL DEFAULT '',
    video_id TEXT NOT NULL DEFAULT '', report_date TEXT NOT NULL, impressions REAL, clicks REAL,
    cost REAL, currency_code TEXT, video_views REAL, conversions REAL,
    source_file_name TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
    UNIQUE(campaign_id,report_date,video_id)
  )""")
  # V1.3.0 traffic-source rows retain the distinction between advertising and non-paid sources.
  c.execute("""CREATE TABLE IF NOT EXISTS youtube_traffic_source_daily (
    id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL, report_date TEXT NOT NULL,
    traffic_source TEXT NOT NULL, traffic_class TEXT NOT NULL CHECK(traffic_class IN ('paid_advertising','organic_youtube','non_paid_other','unknown')),
    views REAL, watch_time_hours REAL, average_view_duration_seconds REAL, subscribers_gained REAL,
    impressions REAL, impressions_ctr_pct REAL, source_file_name TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
    UNIQUE(video_id,report_date,traffic_source)
  )""")
  # V1.4.0 audience-retention curve points; source files are researcher-supplied.
  c.execute("""CREATE TABLE IF NOT EXISTS youtube_retention_points (
    id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL, video_time_seconds REAL NOT NULL,
    retention_pct REAL NOT NULL CHECK(retention_pct>=0 AND retention_pct<=100),
    relative_retention_pct REAL, segment_label TEXT NOT NULL DEFAULT '', sample_type TEXT NOT NULL DEFAULT '',
    source_file_name TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
    UNIQUE(video_id,video_time_seconds,sample_type)
  )""")
  # V1.5.0 researcher-labelled music sections and optional section-level audio descriptors.
  c.execute("""CREATE TABLE IF NOT EXISTS youtube_music_sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL, section_label TEXT NOT NULL,
    start_seconds REAL NOT NULL, end_seconds REAL NOT NULL, sample_type TEXT NOT NULL DEFAULT '',
    mean_lufs REAL, rms_dbfs REAL, spectral_centroid_hz REAL, tempo_bpm REAL, energy REAL,
    source_file_name TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
    UNIQUE(video_id,start_seconds,sample_type)
  )""")
  c.execute("""CREATE TABLE IF NOT EXISTS dataset_recording_metadata (id INTEGER PRIMARY KEY AUTOINCREMENT, file_sha256 TEXT NOT NULL, dataset_partition TEXT NOT NULL CHECK(dataset_partition IN ('training','external_test')), recording_title TEXT NOT NULL DEFAULT '', artist_or_performer TEXT NOT NULL DEFAULT '', country TEXT NOT NULL DEFAULT '', region TEXT NOT NULL DEFAULT '', tradition TEXT NOT NULL DEFAULT '', genre TEXT NOT NULL DEFAULT '', subgenre TEXT NOT NULL DEFAULT '', recording_year INTEGER, source_reference TEXT NOT NULL DEFAULT '', rights_status TEXT NOT NULL DEFAULT 'unknown' CHECK(rights_status IN ('unknown','owned','public_domain','licensed','permission_pending','restricted')), license_name TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(file_sha256,dataset_partition))""")
  # External test data are isolated from the training annotation tables.
  c.execute("""CREATE TABLE IF NOT EXISTS external_test_annotations (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, file_name TEXT NOT NULL,
    file_sha256 TEXT NOT NULL, start_s REAL NOT NULL, end_s REAL NOT NULL,
    instrument_family TEXT NOT NULL, instrument_label TEXT NOT NULL DEFAULT '',
    annotator TEXT NOT NULL DEFAULT '', annotation_source TEXT NOT NULL DEFAULT 'human-listening',
    notes TEXT NOT NULL DEFAULT '', feature_json TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS external_test_reviews (
    annotation_id INTEGER PRIMARY KEY REFERENCES external_test_annotations(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','rejected')),
    reviewer TEXT NOT NULL DEFAULT '', review_note TEXT NOT NULL DEFAULT '', reviewed_at TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS external_test_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
    training_source_hashes_json TEXT NOT NULL, external_source_hashes_json TEXT NOT NULL,
    result_json TEXT NOT NULL)""")
  # Seed the documented sample once; no audio measurements are fabricated.
  c.execute('INSERT OR IGNORE INTO benchmark_sets(name,description,created_at) VALUES(?,?,?)', ('TNMAA Tunisian Song Benchmark 2020–2025', 'Five reference tracks (2020–2024) and one experimental track (2025). Links remain empty until the actual audio files are analyzed.', datetime.now(timezone.utc).isoformat()))
  set_row=c.execute('SELECT id FROM benchmark_sets WHERE name=?', ('TNMAA Tunisian Song Benchmark 2020–2025',)).fetchone()
  seed_tracks=[(2020,'Araboush','Nordo','reference','rhythm'),(2021,'Ya Hasra fi al-Mawdoo','Balti','reference','melody'),(2022,'Le Dem','Samara feat. Didine Canon 16','reference',''),(2023,'Ghariba','Nordo','reference','rhythm'),(2024,'Souk','Samara','reference',''),(2025,'Barrani','Nabil Boudhina','experimental','experimental case study')]
  for year,title,artist,role,domain in seed_tracks:
   c.execute('INSERT OR IGNORE INTO benchmark_tracks(benchmark_set_id,year,title,artist,role,declared_domain) VALUES(?,?,?,?,?,?)',(set_row['id'],year,title,artist,role,domain))
init_db()

def store_result(result, owner_user_id=None):
 with conn() as c:
  if owner_user_id:
   cur=c.execute('INSERT INTO analyses(created_at,file_name,result_json,owner_user_id) VALUES(?,?,?,?)',(datetime.now(timezone.utc).isoformat(),result['file_name'],json.dumps(result,ensure_ascii=False),owner_user_id))
  else:
   cur=c.execute('INSERT INTO analyses(created_at,file_name,result_json) VALUES(?,?,?)',(datetime.now(timezone.utc).isoformat(),result['file_name'],json.dumps(result,ensure_ascii=False)))
  result['analysis_id']=cur.lastrowid
 return result

@app.get('/api/health')
def health(): return {'status':'ok','app':app.title,'version':app.version,'architecture':'hybrid-ready modular core','modules':['v0.2 core metrics','key/chroma/tonnetz','rhythm/onsets/tempogram','spectral contrast/MFCC','structure novelty candidates','reference comparison','CENS tonal sequence DTW','beat-phase rhythm descriptors','isolated-vocal pYIN contour','Excel export','research project management','analysis sessions','benchmark dataset manager','academic PDF reports','long-format CSV export','research metadata workbook','descriptive statistics','Pearson and Spearman correlations','PCA exploratory analysis','hierarchical clustering','24-division quarter-tone pitch-class profiling','exploratory maqam template ranking','isolated-stem pYIN melodic contour','windowed modal-profile candidate shifts','pYIN-derived melodic interval analysis','exploratory jins-shape candidates','transposition-invariant interval DTW melody comparison','exploratory major/minor chord-template ranking','windowed spectral timbre descriptors','inter-onset and beat-phase rhythm intelligence','rule-based ornamentation candidate screening','user-defined rhythmic grid profiling and reference-template comparison','human-labelled timbre segment dataset with auditable acoustic feature vectors and CSV export','instrument dataset readiness assessment','leakage-aware nearest-centroid baseline evaluation with recording-group holdout','annotation quality audit with human review workflow','repeated recording-group holdout validation using accepted labels only','exploratory comparison of nearest-centroid, k-nearest-neighbours and Gaussian naive Bayes baselines','separate human-reviewed external test collection','fixed external recording-level validation for baseline instrument classifiers','Tunisian and global music taxonomy','recording-level country tradition genre and provenance metadata','rights and license status tracking','training/external recording catalog and CSV export','pairwise inter-annotator agreement using Cohen kappa on matched segments','multi-instrument segment-presence labels with independent human review','exploratory multi-label one-vs-rest instrument baseline with source-recording-group holdout','optional local Demucs source separation with auditable stem hashes and download endpoints','comparative saved-stem dashboard with provenance and CSV export','reference benchmark dashboard with linked-track descriptive statistics and deviation profiles','academic benchmark PDF reports with coverage, descriptive statistics, experimental deviations and methodological notes','year-indexed musical evolution series with reference-only OLS trend slopes and separate experimental observations','transparent research-readiness checks for benchmark coverage, measurement coverage, metadata and rights documentation','YouTube Studio CSV snapshot ingestion and descriptive audio-performance associations','separate paid YouTube campaign daily imports with pre/during/post phase comparison','traffic-source-level paid vs non-paid performance comparison with explicit unknown-source handling','YouTube audience-retention curve ingestion and descriptive drop/rise analysis with researcher-labelled music sections','temporal alignment of researcher-labelled song sections and optional section-level acoustic descriptors with audience-retention curves']}


def _youtube_video_id(value: str) -> str:
    from urllib.parse import urlparse,parse_qs
    try: parsed=urlparse(value.strip())
    except Exception: raise HTTPException(400,"Invalid YouTube URL")
    host=(parsed.hostname or "").lower()
    if parsed.scheme!="https" or host not in {"youtube.com","www.youtube.com","m.youtube.com","youtu.be","music.youtube.com"}:
        raise HTTPException(400,"Please provide a valid HTTPS YouTube URL")
    if host=="youtu.be": video_id=parsed.path.strip("/").split("/")[0]
    elif parsed.path=="/watch": video_id=parse_qs(parsed.query).get("v",[""])[0]
    else:
        parts=[x for x in parsed.path.split("/") if x]
        video_id=parts[1] if len(parts)>=2 and parts[0] in {"embed","shorts","live"} else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}",video_id or ""): raise HTTPException(400,"Could not extract a valid YouTube video ID")
    return video_id
def _youtube_iso_duration_seconds(value):
    if not value: return None
    match=re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",value)
    if not match: return None
    h,m,s=(int(x or 0) for x in match.groups())
    return h*3600+m*60+s
@app.post("/api/youtube/resolve")
def resolve_youtube_video(payload: dict):
    url=str(payload.get("url") or "").strip(); video_id=_youtube_video_id(url)
    canonical="https://www.youtube.com/watch?v="+video_id
    result={"video_id":video_id,"url":canonical,"title":"","artist":"","channel":"","published_at":"","year":None,"duration_seconds":None,"views":None,"thumbnail_url":"","metadata_source":"","missing_fields":[],"needs_manual_review":True}
    api_key=os.environ.get("YOUTUBE_API_KEY","").strip()
    if api_key:
        endpoint="https://www.googleapis.com/youtube/v3/videos?"+urllib.parse.urlencode({"part":"snippet,contentDetails,statistics","id":video_id,"key":api_key})
        try:
            req=urllib.request.Request(endpoint,headers={"User-Agent":"TNMAA/1.5"})
            with urllib.request.urlopen(req,timeout=8) as response: data=json.loads(response.read().decode("utf-8"))
            items=data.get("items") or []
            if items:
                item=items[0]; sn=item.get("snippet",{}); stats=item.get("statistics",{}); details=item.get("contentDetails",{})
                published=sn.get("publishedAt","")
                result.update({"title":sn.get("title",""),"artist":sn.get("channelTitle",""),"channel":sn.get("channelTitle",""),"published_at":published,"year":int(published[:4]) if len(published)>=4 and published[:4].isdigit() else None,"duration_seconds":_youtube_iso_duration_seconds(details.get("duration")),"views":int(stats["viewCount"]) if str(stats.get("viewCount","")).isdigit() else None,"thumbnail_url":(sn.get("thumbnails",{}).get("high") or sn.get("thumbnails",{}).get("default") or {}).get("url",""),"metadata_source":"YouTube Data API"})
        except Exception as exc: logger.warning("YouTube Data API lookup failed for %s: %s",video_id,exc)
    if not result["title"]:
        endpoint="https://www.youtube.com/oembed?"+urllib.parse.urlencode({"url":canonical,"format":"json"})
        try:
            req=urllib.request.Request(endpoint,headers={"User-Agent":"TNMAA/1.5"})
            with urllib.request.urlopen(req,timeout=8) as response: data=json.loads(response.read().decode("utf-8"))
            result.update({"title":data.get("title",""),"artist":data.get("author_name",""),"channel":data.get("author_name",""),"thumbnail_url":data.get("thumbnail_url",""),"metadata_source":"YouTube oEmbed"})
        except Exception as exc: logger.warning("YouTube oEmbed lookup failed for %s: %s",video_id,exc)
    result["missing_fields"]=[name for name in ("title","artist","year") if not result.get(name)]
    result["needs_manual_review"]=bool(result["missing_fields"])
    result["status"]="resolved" if result["title"] else "not_resolved"
    result["message"]="تم استخراج بيانات الفيديو المتاحة. راجع اسم الفنان والسنة قبل اعتماد السجل." if result["title"] else "لم يتمكن YouTube من إرجاع بيانات هذا الفيديو؛ أدخل المعلومات الناقصة يدوياً وتأكد من أن الفيديو متاح للعامة."
    return result


# Background audio analysis: one isolated worker at a time, with SQLite leases.
_JOB_TASKS=set()
_ANALYSIS_WORKER_SEMAPHORE=asyncio.Semaphore(1)
async def _run_analysis_job(job_id: str):
    async with _ANALYSIS_WORKER_SEMAPHORE:
        owner=f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex}"
        token=claim_job_fenced(DB,job_id,owner,lease_seconds=60)
        if token is None: return
        async def heartbeat():
            while True:
                await asyncio.sleep(20)
                if not renew_lease(DB,job_id,owner,lease_seconds=60): return
        heartbeat_task=asyncio.create_task(heartbeat())
        async def on_attempt(n):
            with conn() as c: c.execute("UPDATE analysis_jobs SET attempts=?,updated_at=? WHERE id=? AND status='running' AND worker_owner=?",(n,datetime.now(timezone.utc).isoformat(),job_id,owner))
        try:
            command=default_worker_command("backend.analysis_job_worker",job_id,"--fencing-token",str(token))
            await run_worker_with_retries(command,cwd=ROOT,max_restarts=1,timeout_seconds=3600,on_attempt=on_attempt)
        except Exception as exc:
            logger.exception("TNMAA background analysis job failed: %s",job_id)
            with conn() as c:
                c.execute("UPDATE analysis_jobs SET status='failed',last_error=?,updated_at=?,worker_owner='',worker_lease_until='' WHERE id=? AND worker_owner=? AND fencing_token=?",(str(exc)[:2000],datetime.now(timezone.utc).isoformat(),job_id,owner,token))
        finally:
            heartbeat_task.cancel()
            release_lease(DB,job_id,owner)
def _schedule_analysis_job(job_id: str):
    task=asyncio.create_task(_run_analysis_job(job_id))
    _JOB_TASKS.add(task); task.add_done_callback(_JOB_TASKS.discard)
@app.on_event("startup")
async def recover_interrupted_analysis_jobs():
    with conn() as c:
        rows=c.execute("SELECT id FROM analysis_jobs WHERE status IN ('queued','retryable') OR (status='running' AND (worker_lease_until='' OR worker_lease_until<=?)) ORDER BY created_at",(datetime.now(timezone.utc).isoformat(),)).fetchall()
    for row in rows: _schedule_analysis_job(row["id"])
@app.post("/api/analyze/jobs")
async def create_analysis_job(request: Request, file: UploadFile=File(...), advanced: bool=Form(True)):
    owner_user_id = _request_owner(request)
    if owner_user_id:
        from .ownership import require_owner_column, OwnershipSchemaUnavailable
        try:
            with conn() as c:
                require_owner_column(c, "analysis_jobs")
                require_owner_column(c, "analyses")
        except OwnershipSchemaUnavailable as exc:
            raise HTTPException(503, "Account ownership schema is not ready; analysis job was not created.") from exc
    suffix=Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED: raise HTTPException(400,"Supported formats: MP3, WAV, FLAC, OGG, M4A")
    job_id=uuid.uuid4().hex; job_dir=DATA_DIR/"analysis_jobs"/job_id
    job_dir.mkdir(parents=True,exist_ok=False)
    source=job_dir/("source"+suffix)
    try:
        _, source_digest = await _write_upload_limited(file, source)
        now=datetime.now(timezone.utc).isoformat()
        with conn() as c:
            if owner_user_id:
                c.execute("INSERT INTO analysis_jobs(id,created_at,updated_at,file_name,source_path,source_sha256,checkpoint_path,advanced,status,owner_user_id) VALUES(?,?,?,?,?,?,?,?, 'queued',?)",(job_id,now,now,file.filename or "audio",str(source),source_digest,str(job_dir/"checkpoint.json"),int(advanced),owner_user_id))
            else:
                c.execute("INSERT INTO analysis_jobs(id,created_at,updated_at,file_name,source_path,source_sha256,checkpoint_path,advanced,status) VALUES(?,?,?,?,?,?,?,?, 'queued')",(job_id,now,now,file.filename or "audio",str(source),source_digest,str(job_dir/"checkpoint.json"),int(advanced)))
        _schedule_analysis_job(job_id)
        return {"job_id":job_id,"status":"queued","message":"Analysis accepted; poll the job endpoint for status."}
    except Exception:
        shutil.rmtree(job_dir,ignore_errors=True); raise
@app.get("/api/analyze/jobs/{job_id}")
def get_analysis_job(job_id: str, request: Request):
    owner_user_id = _request_owner(request)
    with conn() as c:
        if owner_user_id:
            from .ownership import require_owned_record, OwnershipSchemaUnavailable, OwnedResourceNotFound
            try:
                row = require_owned_record(c, "analysis_jobs", job_id, owner_user_id)
            except OwnershipSchemaUnavailable as exc:
                raise HTTPException(503, "Account ownership schema is not ready.") from exc
            except OwnedResourceNotFound:
                raise HTTPException(404, "Analysis job not found")
        else:
            row=c.execute("SELECT * FROM analysis_jobs WHERE id=?",(job_id,)).fetchone()
    if not row: raise HTTPException(404,"Analysis job not found")
    fields=("id","created_at","updated_at","file_name","source_sha256","status","attempts","last_error","result_analysis_id")
    return {key: row[key] for key in fields}

@app.post('/api/analyze')
async def analyze(file:UploadFile=File(...),advanced:bool=True,request:Request=None):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  with tempfile.NamedTemporaryFile(delete=False,suffix=suffix) as tmp: temp=tmp.name
  await _write_upload_limited(file, Path(temp))
  def _analyze_audio_bundle():
   result=analyze_audio(temp,file.filename or 'audio')
   if advanced:
    try:
     result['advanced']=analyze_advanced(temp)
     try: result['musicology']=analyze_maqam_profile(temp)
     except Exception as maqam_exc: result['musicology_error']=str(maqam_exc)
    except Exception as exc: result['advanced_error']=str(exc)
   return result
  result=await _run_music_analysis(_analyze_audio_bundle)
  return store_result(result,_request_owner(request))
 except HTTPException: raise
 except Exception as exc: raise HTTPException(422,detail=f'Audio analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/musicology/phrase-analysis')
async def phrase_analysis(file:UploadFile=File(...), window_s:float=8.0, hop_s:float=4.0):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  result=await _run_music_analysis(analyze_melodic_modal_timeline,temp,window_s=window_s,hop_s=hop_s)
  result['file_name']=file.filename or 'vocal_stem'
  return result
 except HTTPException: raise
 except Exception as exc: raise HTTPException(422,detail=f'Phrase-level musicology analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/musicology/melodic-detail')
async def melodic_detail(file:UploadFile=File(...)):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  vocal=await _run_music_analysis(analyze_vocal_stem,temp)
  events=vocal.get('note_events',[])
  return {'file_name':file.filename or 'vocal_stem',
          'interval_analysis':intervals_from_note_events(events),
          'jins_candidates':detect_jins_candidates(events),
          'note_events':events}
 except HTTPException: raise
 except Exception as exc: raise HTTPException(422,detail=f'Melodic detail analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/musicology/compare-melodies')
async def compare_melodies(reference_file:UploadFile=File(...),comparison_file:UploadFile=File(...)):
 # Two files are accepted, but the request is bounded before either file is
 # decoded or copied to temporary storage.
 total_bytes=_uploaded_size(reference_file)+_uploaded_size(comparison_file)
 if total_bytes>2*MAX_AUDIO_UPLOAD_BYTES:
  raise HTTPException(413,'Combined melody comparison exceeds the 40 MiB total upload limit')
 temps=[]
 try:
  extracted=[]
  for upload in (reference_file,comparison_file):
   suffix=Path(upload.filename or '').suffix.lower()
   if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
   path=await _limited_temp_upload(upload,suffix)
   temps.append(path); extracted.append(await _run_music_analysis(analyze_vocal_stem,path))
  result=await _run_music_analysis(compare_melodic_contours,extracted[0].get('note_events',[]),extracted[1].get('note_events',[]))
  return {'reference_file':reference_file.filename or 'reference',
          'comparison_file':comparison_file.filename or 'comparison', **result}
 except HTTPException: raise
 except Exception as exc: raise HTTPException(422,detail=f'Melodic contour comparison failed: {exc}')
 finally:
  for temp in temps:
   if os.path.exists(temp): os.unlink(temp)

@app.post('/api/musicology/maqam-profile')
async def maqam_profile(file:UploadFile=File(...)):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  profile=await _run_music_analysis(analyze_maqam_profile,temp)
  return {'file_name':file.filename or 'audio', **profile}
 except HTTPException: raise
 except Exception as exc: raise HTTPException(422,detail=f'Maqam profile analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/intelligence/analyze')
async def intelligent_music_analysis(file:UploadFile=File(...)):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  result=await _run_music_analysis(analyze_intelligent_music,temp)
  result['file_name']=file.filename or 'audio'
  return result
 except HTTPException: raise
 except ValueError as exc: raise HTTPException(422,str(exc))
 except Exception as exc: raise HTTPException(422,detail=f'Intelligent music analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/intelligence/rhythm-pattern')
async def rhythm_pattern_analysis(file:UploadFile=File(...), beats_per_bar:int=Form(4), subdivisions:int=Form(4), reference_pattern:str=Form('')):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  pattern=None
  if reference_pattern.strip():
   try: pattern=[float(x.strip()) for x in reference_pattern.split(',') if x.strip()]
   except ValueError: raise HTTPException(400,'Reference pattern must be comma-separated numeric weights.')
  result=await _run_music_analysis(analyze_rhythm_pattern,temp,beats_per_bar=beats_per_bar,subdivisions=subdivisions,reference_pattern=pattern)
  result['file_name']=file.filename or 'audio'
  return result
 except HTTPException: raise
 except ValueError as exc: raise HTTPException(422,str(exc))
 except Exception as exc: raise HTTPException(422,detail=f'Rhythm pattern analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/intelligence/ornamentation')
async def ornamentation_analysis(file:UploadFile=File(...)):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  vocal=await _run_music_analysis(analyze_vocal_stem,temp)
  result=analyze_ornamentation_events(vocal.get('note_events',[]))
  result['file_name']=file.filename or 'vocal_stem'
  result['pitch_tracking_method']=vocal.get('method')
  return result
 except HTTPException: raise
 except ValueError as exc: raise HTTPException(422,str(exc))
 except Exception as exc: raise HTTPException(422,detail=f'Ornamentation screening failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.post('/api/analyze-batch')
async def analyze_batch(files:list[UploadFile]=File(...),advanced:bool=True,request:Request=None):
 if not files: raise HTTPException(400,'Upload at least one audio file')
 if len(files)>MAX_AUDIO_BATCH_FILES: raise HTTPException(400,f'Maximum {MAX_AUDIO_BATCH_FILES} files per batch')
 total_bytes=sum(_uploaded_size(file) for file in files)
 if total_bytes>MAX_AUDIO_BATCH_UPLOAD_BYTES:
  raise HTTPException(413,'Combined audio batch exceeds the 120 MiB total upload limit')
 results=[]
 for file in files:
  results.append(await analyze(file,advanced,request))
 return {'count':len(results),'results':results}

@app.post('/api/analyze-vocal-stem')
async def analyze_vocal(file:UploadFile=File(...)):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  result=await _run_music_analysis(analyze_vocal_stem,temp)
  result['file_name']=file.filename or 'vocal_stem'
  return result
 except HTTPException: raise
 except Exception as exc: raise HTTPException(422,detail=f'Vocal melody analysis failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.get('/api/analyses')
def analyses(request:Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=c.execute('SELECT id,created_at,file_name FROM analyses WHERE owner_user_id=? ORDER BY id DESC',(owner,)).fetchall()
  else:
   rows=c.execute('SELECT id,created_at,file_name FROM analyses ORDER BY id DESC').fetchall()
 return [dict(x) for x in rows]

@app.get('/api/analyses/{analysis_id}')
def analysis_detail(analysis_id:int,request:Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   row=c.execute('SELECT result_json FROM analyses WHERE id=? AND owner_user_id=?',(analysis_id,owner)).fetchone()
  else:
   row=c.execute('SELECT result_json FROM analyses WHERE id=?',(analysis_id,)).fetchone()
 if not row: raise HTTPException(404,'Analysis not found')
 return json.loads(row['result_json'])

@app.post('/api/compare')
def compare(payload:dict,request:Request):
 ref_id=payload.get('reference_id'); exp_id=payload.get('experimental_id')
 if not ref_id or not exp_id: raise HTTPException(400,'reference_id and experimental_id are required')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   r=c.execute('SELECT result_json FROM analyses WHERE id=? AND owner_user_id=?',(ref_id,owner)).fetchone()
   e=c.execute('SELECT result_json FROM analyses WHERE id=? AND owner_user_id=?',(exp_id,owner)).fetchone()
  else:
   r=c.execute('SELECT result_json FROM analyses WHERE id=?',(ref_id,)).fetchone()
   e=c.execute('SELECT result_json FROM analyses WHERE id=?',(exp_id,)).fetchone()
 if not r or not e: raise HTTPException(404,'One or both analysis IDs were not found')
 a=json.loads(r['result_json']); b=json.loads(e['result_json'])

 return {'reference':{'id':ref_id,'file_name':a['file_name']},'experimental':{'id':exp_id,'file_name':b['file_name']},**comparison(a,b)}

@app.post('/api/compare/relative')
def relative_analysis_comparison(payload:dict,request:Request=None):
 ids=payload.get('analysis_ids')
 reference_id=payload.get('reference_id')
 if not isinstance(ids,list) or not ids:
  raise HTTPException(400,'analysis_ids must be a non-empty list')
 if len(ids)>28:
  raise HTTPException(400,'A maximum of 28 analyses can be compared at once')
 if any(not isinstance(x,int) or isinstance(x,bool) for x in ids):
  raise HTTPException(400,'analysis_ids must contain integer IDs')
 if len(ids)!=len(set(ids)):
  raise HTTPException(400,'analysis_ids must not contain duplicates')
 if reference_id is not None and (not isinstance(reference_id,int) or isinstance(reference_id,bool) or reference_id not in ids):
  raise HTTPException(400,'reference_id must be one of the selected analysis_ids')
 placeholders=','.join('?' for _ in ids)
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=c.execute(f'SELECT id,file_name,result_json FROM analyses WHERE id IN ({placeholders}) AND owner_user_id=?',(*ids,owner)).fetchall()
  else:
   rows=c.execute(f'SELECT id,file_name,result_json FROM analyses WHERE id IN ({placeholders})',tuple(ids)).fetchall()
 by_id={int(row['id']):row for row in rows}
 missing=[analysis_id for analysis_id in ids if analysis_id not in by_id]
 if missing:
  raise HTTPException(404,detail={'message':'Some analyses were not found','missing_analysis_ids':missing})
 tracks=[]
 for analysis_id in ids:
  row=by_id[analysis_id]
  result=json.loads(row['result_json'])
  tracks.append({'id':str(analysis_id),'title':row['file_name'],'metrics':_benchmark_numeric_metrics(result)})
 metric_units={
  'integrated_lufs_ebu_r128':'LUFS',
  'lra_ebu_tech3342_lu':'LU',
  'lra_approx_lu':'LU (approximation)',
  'sample_peak_dbfs':'dBFS',
  'true_peak_dbtp_16x':'dBTP (16x estimate)',
  'true_peak_dbfs_4x':'dBFS (historical 4x estimate)',
  'rms_dbfs':'dBFS',
  'crest_factor_db':'dB',
  'spectral_centroid_hz_mean':'Hz',
  'spectral_bandwidth_hz_mean':'Hz',
  'spectral_rolloff_85_hz_mean':'Hz',
  'spectral_flatness_mean':'ratio',
  'estimated_tempo_bpm':'BPM (estimated)',
  'stereo_correlation':'correlation',
  'side_to_mid_db':'dB',
 }
 result=build_relative_comparison(tracks,metric_units,reference_id=str(reference_id) if reference_id is not None else None)
 result['tracks']=[{'id':int(t['id']),'title':t['title']} for t in result['tracks']]
 result['reference_track_id']=reference_id
 for metric in result['metrics']:
  metric['reference_track_id']=reference_id
  for value in metric['values']:
   value['track_id']=int(value['track_id'])
 return result

@app.patch('/api/analyses/{analysis_id}/annotations')
def annotate(analysis_id:int,payload:dict,request:Request=None):
 labels=payload.get('sections',[])
 allowed={'Intro','Verse','Pre-Chorus','Chorus','Bridge','Outro','Instrumental','Other'}
 for s in labels:
  if s.get('label') not in allowed or not isinstance(s.get('start_seconds'),(int,float)) or not isinstance(s.get('end_seconds'),(int,float)) or s['start_seconds']<0 or s['end_seconds']<=s['start_seconds']:
   raise HTTPException(400,'Invalid section annotation')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try: require_owner_column(c,'analyses')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   row=c.execute('SELECT result_json FROM analyses WHERE id=? AND owner_user_id=?',(analysis_id,owner)).fetchone()
  else:
   row=c.execute('SELECT result_json FROM analyses WHERE id=?',(analysis_id,)).fetchone()
  if not row: raise HTTPException(404,'Analysis not found')
  d=json.loads(row['result_json']); d['user_section_annotations']=labels
  if owner: c.execute('UPDATE analyses SET result_json=? WHERE id=? AND owner_user_id=?',(json.dumps(d,ensure_ascii=False),analysis_id,owner))
  else: c.execute('UPDATE analyses SET result_json=? WHERE id=?',(json.dumps(d,ensure_ascii=False),analysis_id))
 return {'analysis_id':analysis_id,'user_section_annotations':labels}

# --- Music Project Management (v0.4.1) ---------------------------------------
def _utc_now():
 return datetime.now(timezone.utc).isoformat()

@app.get('/api/projects')
def list_projects(request:Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=c.execute("""SELECT p.*, COUNT(pa.analysis_id) AS analysis_count, (SELECT COUNT(*) FROM analysis_sessions s WHERE s.project_id=p.id AND s.owner_user_id=?) AS session_count FROM projects p LEFT JOIN project_analyses pa ON pa.project_id=p.id AND pa.owner_user_id=? WHERE p.owner_user_id=? GROUP BY p.id ORDER BY p.updated_at DESC, p.id DESC""",(owner,owner,owner)).fetchall()
  else:
   rows=c.execute("""SELECT p.*, COUNT(pa.analysis_id) AS analysis_count, (SELECT COUNT(*) FROM analysis_sessions s WHERE s.project_id=p.id) AS session_count FROM projects p LEFT JOIN project_analyses pa ON pa.project_id=p.id GROUP BY p.id ORDER BY p.updated_at DESC, p.id DESC""").fetchall()
 return [dict(r) for r in rows]

@app.post('/api/projects')
def create_project(payload:dict,request:Request):
 name=str(payload.get('name','')).strip(); description=str(payload.get('description','')).strip()
 if not name or len(name)>120: raise HTTPException(400,'Project name is required and must be 120 characters or fewer')
 if len(description)>4000: raise HTTPException(400,'Project description is too long')
 now=_utc_now()
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   cur=c.execute('INSERT INTO projects(name,description,created_at,updated_at,owner_user_id) VALUES(?,?,?,?,?)',(name,description,now,now,owner))
  else:
   cur=c.execute('INSERT INTO projects(name,description,created_at,updated_at) VALUES(?,?,?,?)',(name,description,now,now))
  return dict(c.execute('SELECT * FROM projects WHERE id=?',(cur.lastrowid,)).fetchone())

@app.get('/api/projects/{project_id}')
def get_project(project_id:int,request:Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   project=c.execute('SELECT * FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone()
   ars=c.execute('SELECT a.id,a.created_at,a.file_name,pa.added_at FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id AND a.owner_user_id=? WHERE pa.project_id=? AND pa.owner_user_id=? ORDER BY pa.added_at DESC',(owner,project_id,owner)).fetchall()
   sessions=c.execute('SELECT id,title,purpose,notes,analysis_ids_json,created_at,updated_at FROM analysis_sessions WHERE project_id=? AND owner_user_id=? ORDER BY created_at DESC',(project_id,owner)).fetchall()
  else:
   project=c.execute('SELECT * FROM projects WHERE id=?',(project_id,)).fetchone()
   ars=c.execute('SELECT a.id,a.created_at,a.file_name,pa.added_at FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id WHERE pa.project_id=? ORDER BY pa.added_at DESC',(project_id,)).fetchall()
   sessions=c.execute('SELECT id,title,purpose,notes,analysis_ids_json,created_at,updated_at FROM analysis_sessions WHERE project_id=? ORDER BY created_at DESC',(project_id,)).fetchall()
  if not project: raise HTTPException(404,'Project not found')
 return {'project':dict(project),'analyses':[dict(r) for r in ars],'sessions':[{**dict(r),'analysis_ids':json.loads(r['analysis_ids_json'])} for r in sessions]}

@app.patch('/api/projects/{project_id}')
def update_project(project_id:int,payload:dict,request:Request):
 fields={k:payload[k] for k in ('name','description') if k in payload}
 if 'name' in fields:
  fields['name']=str(fields['name']).strip()
  if not fields['name'] or len(fields['name'])>120: raise HTTPException(400,'Invalid project name')
 if 'description' in fields:
  fields['description']=str(fields['description']).strip()
  if len(fields['description'])>4000: raise HTTPException(400,'Project description is too long')
 if not fields: raise HTTPException(400,'No editable fields supplied')
 fields['updated_at']=_utc_now()
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   exists=c.execute('SELECT 1 FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone()
  else:
   exists=c.execute('SELECT 1 FROM projects WHERE id=?',(project_id,)).fetchone()
  if not exists: raise HTTPException(404,'Project not found')
  where=' WHERE id=? AND owner_user_id=?' if owner else ' WHERE id=?'
  params=(*fields.values(),project_id,owner) if owner else (*fields.values(),project_id)
  c.execute('UPDATE projects SET '+', '.join(f'{k}=?' for k in fields)+where,params)
  if owner:
   return dict(c.execute('SELECT * FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone())
  return dict(c.execute('SELECT * FROM projects WHERE id=?',(project_id,)).fetchone())

@app.delete('/api/projects/{project_id}')
def delete_project(project_id:int,request:Request):
 owner=_request_owner(request)
 with conn() as c:
  c.execute('PRAGMA foreign_keys=ON')
  if owner:
   cur=c.execute('DELETE FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner))
  else:
   cur=c.execute('DELETE FROM projects WHERE id=?',(project_id,))
  if not cur.rowcount: raise HTTPException(404,'Project not found')
 return {'deleted':True,'project_id':project_id,'note':'Project links and sessions were deleted; source analyses were preserved.'}

@app.post('/api/projects/{project_id}/analyses')
def add_project_analyses(project_id:int,payload:dict,request:Request):
 ids=payload.get('analysis_ids',[])
 if not isinstance(ids,list) or not ids or len(ids)>500 or any(not isinstance(x,int) or x<=0 for x in ids): raise HTTPException(400,'analysis_ids must be a non-empty list of positive integer IDs')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   project=c.execute('SELECT 1 FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone()
   ids=sorted(set(ids)); marks=','.join('?' for _ in ids)
   found={r['id'] for r in c.execute(f'SELECT id FROM analyses WHERE id IN ({marks}) AND owner_user_id=?',(*ids,owner)).fetchall()}
  else:
   project=c.execute('SELECT 1 FROM projects WHERE id=?',(project_id,)).fetchone()
   ids=sorted(set(ids)); marks=','.join('?' for _ in ids)
   found={r['id'] for r in c.execute(f'SELECT id FROM analyses WHERE id IN ({marks})',ids).fetchall()}
  if not project: raise HTTPException(404,'Project not found')
  missing=sorted(set(ids)-found)
  if missing: raise HTTPException(404,detail={'message':'Analysis IDs not found','missing_ids':missing})
  now=_utc_now()
  if owner:
   c.executemany('INSERT OR IGNORE INTO project_analyses(project_id,analysis_id,added_at,owner_user_id) VALUES(?,?,?,?)',[(project_id,x,now,owner) for x in ids])
   c.execute('UPDATE projects SET updated_at=? WHERE id=? AND owner_user_id=?',(now,project_id,owner))
  else:
   c.executemany('INSERT OR IGNORE INTO project_analyses(project_id,analysis_id,added_at) VALUES(?,?,?)',[(project_id,x,now) for x in ids])
   c.execute('UPDATE projects SET updated_at=? WHERE id=?',(now,project_id))
 return {'project_id':project_id,'added_analysis_ids':ids}

@app.delete('/api/projects/{project_id}/analyses/{analysis_id}')
def remove_project_analysis(project_id:int,analysis_id:int,request:Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   cur=c.execute('DELETE FROM project_analyses WHERE project_id=? AND analysis_id=? AND owner_user_id=?',(project_id,analysis_id,owner))
   c.execute('UPDATE projects SET updated_at=? WHERE id=? AND owner_user_id=?',(_utc_now(),project_id,owner))
  else:
   cur=c.execute('DELETE FROM project_analyses WHERE project_id=? AND analysis_id=?',(project_id,analysis_id))
   c.execute('UPDATE projects SET updated_at=? WHERE id=?',(_utc_now(),project_id))
  if not cur.rowcount: raise HTTPException(404,'Project-analysis link not found')
 return {'removed':True,'project_id':project_id,'analysis_id':analysis_id,'note':'The source analysis remains in the analysis library.'}

@app.get('/api/sessions')
def list_sessions(request:Request,project_id:int|None=None):
 owner=_request_owner(request) if request else None
 with conn() as c:
  if owner and project_id is None:
   rows=c.execute('SELECT s.*,p.name AS project_name FROM analysis_sessions s JOIN projects p ON p.id=s.project_id AND p.owner_user_id=? WHERE s.owner_user_id=? ORDER BY s.created_at DESC',(owner,owner)).fetchall()
  elif owner:
   rows=c.execute('SELECT s.*,p.name AS project_name FROM analysis_sessions s JOIN projects p ON p.id=s.project_id AND p.owner_user_id=? WHERE s.project_id=? AND s.owner_user_id=? ORDER BY s.created_at DESC',(owner,project_id,owner)).fetchall()
  elif project_id is None:
   rows=c.execute('SELECT s.*,p.name AS project_name FROM analysis_sessions s JOIN projects p ON p.id=s.project_id ORDER BY s.created_at DESC').fetchall()
  else:
   rows=c.execute('SELECT s.*,p.name AS project_name FROM analysis_sessions s JOIN projects p ON p.id=s.project_id WHERE s.project_id=? ORDER BY s.created_at DESC',(project_id,)).fetchall()
 return [{**dict(r),'analysis_ids':json.loads(r['analysis_ids_json'])} for r in rows]

@app.post('/api/sessions')
def create_session(payload:dict,request:Request):
 project_id=payload.get('project_id'); title=str(payload.get('title','')).strip(); purpose=str(payload.get('purpose','')).strip(); notes=str(payload.get('notes','')).strip(); ids=payload.get('analysis_ids',[])
 if not isinstance(project_id,int) or project_id<=0: raise HTTPException(400,'project_id is required')
 if not title or len(title)>160: raise HTTPException(400,'Session title is required and must be 160 characters or fewer')
 if not isinstance(ids,list) or len(ids)>500 or any(not isinstance(x,int) or x<=0 for x in ids): raise HTTPException(400,'analysis_ids must be a list of positive integer IDs')
 if len(purpose)>500 or len(notes)>10000: raise HTTPException(400,'Purpose or notes exceed allowed length')
 ids=sorted(set(ids)); now=_utc_now(); owner=_request_owner(request)
 with conn() as c:
  if owner:
   project=c.execute('SELECT 1 FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone()
  else:
   project=c.execute('SELECT 1 FROM projects WHERE id=?',(project_id,)).fetchone()
  if not project: raise HTTPException(404,'Project not found')
  if ids:
   marks=','.join('?' for _ in ids)
   if owner:
    found={r['id'] for r in c.execute(f'SELECT id FROM analyses WHERE id IN ({marks}) AND owner_user_id=?',(*ids,owner)).fetchall()}
   else:
    found={r['id'] for r in c.execute(f'SELECT id FROM analyses WHERE id IN ({marks})',ids).fetchall()}
   if found!=set(ids): raise HTTPException(404,detail={'message':'One or more analyses were not found','missing_ids':sorted(set(ids)-found)})
   if owner:
    c.executemany('INSERT OR IGNORE INTO project_analyses(project_id,analysis_id,added_at,owner_user_id) VALUES(?,?,?,?)',[(project_id,x,now,owner) for x in ids])
   else:
    c.executemany('INSERT OR IGNORE INTO project_analyses(project_id,analysis_id,added_at) VALUES(?,?,?)',[(project_id,x,now) for x in ids])
  if owner:
   cur=c.execute('INSERT INTO analysis_sessions(project_id,title,purpose,notes,analysis_ids_json,created_at,updated_at,owner_user_id) VALUES(?,?,?,?,?,?,?,?)',(project_id,title,purpose,notes,json.dumps(ids),now,now,owner))
   c.execute('UPDATE projects SET updated_at=? WHERE id=? AND owner_user_id=?',(now,project_id,owner))
   row=c.execute('SELECT * FROM analysis_sessions WHERE id=? AND owner_user_id=?',(cur.lastrowid,owner)).fetchone()
  else:
   cur=c.execute('INSERT INTO analysis_sessions(project_id,title,purpose,notes,analysis_ids_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(project_id,title,purpose,notes,json.dumps(ids),now,now))
   c.execute('UPDATE projects SET updated_at=? WHERE id=?',(now,project_id))
   row=c.execute('SELECT * FROM analysis_sessions WHERE id=?',(cur.lastrowid,)).fetchone()
 return {**dict(row),'analysis_ids':ids}

@app.get('/api/sessions/{session_id}')
def get_session(session_id:int,request:Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   row=c.execute('SELECT s.*,p.name AS project_name FROM analysis_sessions s JOIN projects p ON p.id=s.project_id AND p.owner_user_id=? WHERE s.id=? AND s.owner_user_id=?',(owner,session_id,owner)).fetchone()
  else:
   row=c.execute('SELECT s.*,p.name AS project_name FROM analysis_sessions s JOIN projects p ON p.id=s.project_id WHERE s.id=?',(session_id,)).fetchone()
  if not row: raise HTTPException(404,'Analysis session not found')
  ids=json.loads(row['analysis_ids_json']); details=[]
  if ids:
   marks=','.join('?' for _ in ids)
   if owner:
    details=[dict(r) for r in c.execute(f'SELECT id,created_at,file_name FROM analyses WHERE id IN ({marks}) AND owner_user_id=?',(*ids,owner)).fetchall()]
   else:
    details=[dict(r) for r in c.execute(f'SELECT id,created_at,file_name FROM analyses WHERE id IN ({marks})',ids).fetchall()]
 return {**dict(row),'analysis_ids':ids,'analyses':details}

@app.patch('/api/sessions/{session_id}')
def update_session(session_id:int,payload:dict,request:Request):
 fields={k:payload[k] for k in ('title','purpose','notes') if k in payload}
 if not fields: raise HTTPException(400,'No editable fields supplied')
 if 'title' in fields:
  fields['title']=str(fields['title']).strip()
  if not fields['title'] or len(fields['title'])>160: raise HTTPException(400,'Invalid session title')
 for key,limit in [('purpose',500),('notes',10000)]:
  if key in fields:
   fields[key]=str(fields[key]).strip()
   if len(fields[key])>limit: raise HTTPException(400,f'{key} is too long')
 fields['updated_at']=_utc_now()
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   exists=c.execute('SELECT 1 FROM analysis_sessions WHERE id=? AND owner_user_id=?',(session_id,owner)).fetchone()
   where=' WHERE id=? AND owner_user_id=?'; params=(*fields.values(),session_id,owner)
  else:
   exists=c.execute('SELECT 1 FROM analysis_sessions WHERE id=?',(session_id,)).fetchone()
   where=' WHERE id=?'; params=(*fields.values(),session_id)
  if not exists: raise HTTPException(404,'Analysis session not found')
  c.execute('UPDATE analysis_sessions SET '+', '.join(f'{k}=?' for k in fields)+where,params)
  if owner: row=c.execute('SELECT * FROM analysis_sessions WHERE id=? AND owner_user_id=?',(session_id,owner)).fetchone()
  else: row=c.execute('SELECT * FROM analysis_sessions WHERE id=?',(session_id,)).fetchone()
 return {**dict(row),'analysis_ids':json.loads(row['analysis_ids_json'])}

@app.get('/api/benchmarks')
def list_benchmarks():
 # Benchmark metadata is shared research material; linked private analysis
 # identifiers and filenames are deliberately excluded from this public index.
 with conn() as c:
  sets=c.execute('SELECT * FROM benchmark_sets ORDER BY id').fetchall(); result=[]
  for item in sets:
   tracks=c.execute('SELECT * FROM benchmark_tracks WHERE benchmark_set_id=? ORDER BY year,id',(item['id'],)).fetchall()
   safe_tracks=[]
   for track in tracks:
    row=dict(track); row.pop('linked_analysis_id',None); safe_tracks.append(row)
   result.append({'benchmark_set':dict(item),'tracks':safe_tracks})
 return result

# --- V0.9.7 · measured reference-benchmark dashboard ------------------------
_BENCHMARK_METRICS = (
    'integrated_lufs_ebu_r128', 'lra_ebu_tech3342_lu', 'lra_approx_lu', 'sample_peak_dbfs',
    'true_peak_dbtp_16x', 'true_peak_dbfs_4x', 'rms_dbfs', 'crest_factor_db',
    'spectral_centroid_hz_mean', 'spectral_bandwidth_hz_mean',
    'spectral_rolloff_85_hz_mean', 'spectral_flatness_mean',
    'estimated_tempo_bpm', 'stereo_correlation', 'side_to_mid_db',
)

def _benchmark_numeric_metrics(result):
    values = {}
    for key in _BENCHMARK_METRICS:
        value = result.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)):
            values[key] = float(value)
    bands = result.get('frequency_bands')
    if isinstance(bands, dict):
        for band, details in bands.items():
            if not isinstance(details, dict):
                continue
            value = details.get('energy_percent')
            if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)):
                values[f'frequency_bands.{band}.energy_percent'] = float(value)
    advanced = result.get('advanced', {})
    melody_rhythm = advanced.get('melody_rhythm', {}) if isinstance(advanced, dict) else {}
    for section, key in (('tonal_sequence', 'normalized_chroma_entropy'), ('tonal_sequence', 'adjacent_chroma_stability'), ('rhythm_detail', 'estimated_bpm_beat_tracker'), ('rhythm_detail', 'onset_density_per_second'), ('rhythm_detail', 'beat_interval_cv')):
        section_data = melody_rhythm.get(section, {})
        value = section_data.get(key) if isinstance(section_data, dict) else None
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)):
            values[f'advanced.melody_rhythm.{section}.{key}'] = float(value)
    return values

def _benchmark_report(set_id:int,request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        set_row=c.execute('SELECT * FROM benchmark_sets WHERE id=?',(set_id,)).fetchone()
        if not set_row:
            raise HTTPException(404,'Benchmark set not found')
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'analyses')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            tracks=c.execute('SELECT bt.*,a.file_name AS linked_file_name,a.result_json,a.created_at AS analysis_created_at FROM benchmark_tracks bt LEFT JOIN analyses a ON a.id=bt.linked_analysis_id AND a.owner_user_id=? WHERE bt.benchmark_set_id=? ORDER BY bt.year,bt.id',(owner,set_id)).fetchall()
        else:
            tracks=c.execute('SELECT bt.*,a.file_name AS linked_file_name,a.result_json,a.created_at AS analysis_created_at FROM benchmark_tracks bt LEFT JOIN analyses a ON a.id=bt.linked_analysis_id WHERE bt.benchmark_set_id=? ORDER BY bt.year,bt.id',(set_id,)).fetchall()
    prepared=[]
    for row in tracks:
        item=dict(row)
        raw=item.pop('result_json')
        result=json.loads(raw) if raw else None
        item['measurements']=_benchmark_numeric_metrics(result) if result else {}
        item['analysis_available']=result is not None
        if owner and result is None:
            item['linked_analysis_id']=None
        prepared.append(item)
    reference_rows=[x for x in prepared if x['role']=='reference' and x['analysis_available']]
    metric_names=sorted({k for x in prepared if x['analysis_available'] for k in x['measurements']})
    summaries={}
    for metric in metric_names:
        vals=[x['measurements'][metric] for x in reference_rows if metric in x['measurements']]
        if vals:
            summaries[metric]={'n':len(vals),'mean':statistics.mean(vals),'standard_deviation_sample':statistics.stdev(vals) if len(vals)>1 else None,'minimum':min(vals),'maximum':max(vals)}
    for item in prepared:
        deviations={}
        if item['role']=='experimental' and item['analysis_available']:
            for metric,value in item['measurements'].items():
                ref=summaries.get(metric)
                if not ref:
                    continue
                sd=ref['standard_deviation_sample']
                deviations[metric]={'value':value,'reference_mean':ref['mean'],'difference_from_reference_mean':value-ref['mean'],'z_score':(value-ref['mean'])/sd if sd is not None and sd>0 else None,'reference_n':ref['n']}
        item['experimental_deviations']=deviations
    return {'benchmark_set':dict(set_row),'generated_at':datetime.now(timezone.utc).isoformat(),'tracks':prepared,'reference_summary':summaries,'linked_track_count':sum(1 for x in prepared if x['analysis_available']),'unlinked_track_count':sum(1 for x in prepared if not x['analysis_available']),'method_notes':['Only measurements stored in linked audio analyses are included; unlinked tracks remain missing.','Reference means and sample standard deviations are descriptive and use only linked tracks marked reference.','Experimental differences and z-scores describe deviation from the linked reference subset; they do not establish influence, copying, quality, or causation.','Metrics are compared only when present in the corresponding stored analysis; no imputation is performed.','LRA is an approximation and tempo is an algorithmic estimate; verify by listening.']}

@app.get('/api/benchmarks/{set_id}/evolution')
def benchmark_evolution(set_id: int,request:Request=None):
    """Year-by-year descriptive trends for linked reference analyses only.

    Experimental tracks are returned as separate observations and are never
    included in the reference trend fit.
    """
    report = _benchmark_report(set_id,request)
    tracks = report['tracks']
    reference_tracks = [x for x in tracks if x['role'] == 'reference' and x['analysis_available']]
    experimental_tracks = [x for x in tracks if x['role'] == 'experimental' and x['analysis_available']]
    metric_names = sorted({m for x in tracks if x['analysis_available'] for m in x['measurements']})
    series = {}
    for metric in metric_names:
        refs = [{'year': int(x['year']), 'title': x['title'], 'value': x['measurements'][metric], 'analysis_id': x['linked_analysis_id']} for x in reference_tracks if metric in x['measurements']]
        refs.sort(key=lambda x: x['year'])
        exps = [{'year': int(x['year']), 'title': x['title'], 'value': x['measurements'][metric], 'analysis_id': x['linked_analysis_id']} for x in experimental_tracks if metric in x['measurements']]
        trend = None
        if len(refs) >= 3 and len({x['year'] for x in refs}) >= 3:
            xs = [float(x['year']) for x in refs]
            ys = [float(x['value']) for x in refs]
            xbar, ybar = statistics.mean(xs), statistics.mean(ys)
            denom = sum((x-xbar)**2 for x in xs)
            slope = sum((x-xbar)*(y-ybar) for x,y in zip(xs,ys)) / denom if denom else None
            r_denom = math.sqrt(sum((x-xbar)**2 for x in xs) * sum((y-ybar)**2 for y in ys))
            pearson_r = sum((x-xbar)*(y-ybar) for x,y in zip(xs,ys)) / r_denom if r_denom else None
            trend = {'n': len(refs), 'slope_per_year': slope, 'pearson_r': pearson_r,
                     'direction': 'increasing' if slope is not None and slope > 0 else ('decreasing' if slope is not None and slope < 0 else 'stable_or_undefined'),
                     'first_year': refs[0]['year'], 'last_year': refs[-1]['year']}
        series[metric] = {'reference_points': refs, 'experimental_points': exps, 'trend': trend}
    return {'benchmark_set': report['benchmark_set'], 'generated_at': datetime.now(timezone.utc).isoformat(),
            'reference_track_count': len(reference_tracks), 'experimental_track_count': len(experimental_tracks),
            'unlinked_track_count': report['unlinked_track_count'], 'series': series,
            'method_notes': [
                'Trend fits use only linked tracks marked reference; experimental tracks are shown separately.',
                'A linear slope is descriptive, not evidence of causation or a complete account of musical evolution.',
                'At least three distinct reference years with measured values are required to estimate a trend.',
                'Missing measurements are omitted without interpolation or imputation.',
                'Frequency-band percentages depend on the analyzer definition and should be compared only across compatible analysis versions and settings.'
            ]}

@app.get('/api/benchmarks/{set_id}/evolution.csv')
def benchmark_evolution_csv(set_id: int,request:Request=None):
    data = benchmark_evolution(set_id,request)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['year','title','role','analysis_id','metric','value','trend_slope_per_year','trend_pearson_r','trend_reference_n'])
    for metric, item in data['series'].items():
        trend = item['trend'] or {}
        for role, points in (('reference', item['reference_points']), ('experimental', item['experimental_points'])):
            for point in points:
                writer.writerow([point['year'],point['title'],role,point['analysis_id'],metric,point['value'],trend.get('slope_per_year') if role=='reference' else '',trend.get('pearson_r') if role=='reference' else '',trend.get('n') if role=='reference' else ''])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]), media_type='text/csv; charset=utf-8', headers={'Content-Disposition':'attachment; filename=tnmaa_musical_evolution_v0_9_9.csv'})

# --- V1.0.0 · transparent research-readiness and provenance audit -----------
@app.get('/api/benchmarks/{set_id}/readiness')
def benchmark_research_readiness(set_id: int,request:Request=None):
    report = _benchmark_report(set_id,request)
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'dataset_recording_metadata')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            metadata = c.execute("""SELECT COUNT(*) AS recordings,
                SUM(CASE WHEN rights_status != 'unknown' THEN 1 ELSE 0 END) AS documented_rights,
                SUM(CASE WHEN source_reference != '' THEN 1 ELSE 0 END) AS source_references
                FROM dataset_recording_metadata WHERE owner_user_id=?""",(owner,)).fetchone()
        else:
            metadata = c.execute("""SELECT COUNT(*) AS recordings,
                SUM(CASE WHEN rights_status != 'unknown' THEN 1 ELSE 0 END) AS documented_rights,
                SUM(CASE WHEN source_reference != '' THEN 1 ELSE 0 END) AS source_references
                FROM dataset_recording_metadata""").fetchone()
    metadata_summary = {k: int(metadata[k] or 0) for k in ('recordings','documented_rights','source_references')}
    return build_research_readiness(report, metadata_summary)

@app.get('/api/benchmarks/{set_id}/readiness.csv')
def benchmark_research_readiness_csv(set_id: int,request:Request=None):
    data = benchmark_research_readiness(set_id,request)
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['section','key','status','label','detail'])
    writer.writerow(['metric_coverage_header','metric','tracks_with_measurement','',''])
    for item in data['checks']:
        writer.writerow(['readiness_check', item['key'], item['status'], item['label'], item['detail']])
    for item in data['metric_coverage']:
        writer.writerow(['metric_coverage', item['metric'], '', '', item['tracks_with_measurement']])
    for key, value in data['summary'].items():
        writer.writerow(['summary', key, '', '', value])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]), media_type='text/csv; charset=utf-8',
        headers={'Content-Disposition':'attachment; filename=tnmaa_research_readiness_v1_0_0.csv'})

@app.get('/api/benchmarks/{set_id}/report')
def benchmark_report(set_id:int,request:Request=None):
    return _benchmark_report(set_id,request)

@app.get('/api/benchmarks/{set_id}/report.csv')
def benchmark_report_csv(set_id:int,request:Request=None):
    report=_benchmark_report(set_id,request)
    output=io.StringIO(); writer=csv.writer(output)
    writer.writerow(['benchmark_set','year','title','artist','role','analysis_id','file_name','metric','value','reference_mean','difference_from_reference_mean','z_score','reference_n'])
    for track in report['tracks']:
        for metric,value in track['measurements'].items():
            deviation=track['experimental_deviations'].get(metric,{})
            writer.writerow([report['benchmark_set']['name'],track['year'],track['title'],track['artist'],track['role'],track['linked_analysis_id'],track.get('linked_file_name'),metric,value,deviation.get('reference_mean'),deviation.get('difference_from_reference_mean'),deviation.get('z_score'),deviation.get('reference_n')])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=tnmaa_reference_benchmark_v0_9_9.csv'})

@app.get('/api/benchmarks/{set_id}/report.pdf')
def benchmark_report_pdf(set_id:int,lang:str='ar',request:Request=None):
    report=_benchmark_report(set_id,request)
    try:
        content=build_benchmark_pdf(report,lang=lang)
    except Exception as exc:
        raise HTTPException(500,f'Benchmark PDF generation failed: {exc}')
    from fastapi.responses import Response
    safe_name=f'tnmaa_benchmark_{set_id}_v0_9_9.pdf'
    return Response(content=content,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{safe_name}"'})

@app.post('/api/benchmark-tracks/{track_id}/link-analysis')
def link_benchmark_analysis(track_id:int,payload:dict,request:Request=None):
 analysis_id=payload.get('analysis_id')
 if not isinstance(analysis_id,int) or analysis_id<=0: raise HTTPException(400,'analysis_id must be a positive integer')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   # A private analysis may only be linked to a benchmark track owned by
   # the same account. Shared/legacy corpus tracks require a future explicit
   # curator policy; do not silently permit cross-account linking.
   from .ownership import require_owned_record, OwnershipSchemaUnavailable, OwnedResourceNotFound
   try:
    require_owned_record(c,'benchmark_tracks',track_id,owner)
    require_owned_record(c,'analyses',analysis_id,owner)
   except OwnershipSchemaUnavailable as exc:
    raise HTTPException(503,'Account ownership schema is not ready.') from exc
   except OwnedResourceNotFound:
    raise HTTPException(404,'Benchmark track or analysis not found')
   cur=c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=? AND owner_user_id=?',(analysis_id,track_id,owner))
  else:
   # Backward-compatible single-workspace mode; authenticated requests never
   # fall through to this unscoped branch.
   if not c.execute('SELECT 1 FROM analyses WHERE id=?',(analysis_id,)).fetchone(): raise HTTPException(404,'Analysis not found')
   cur=c.execute('UPDATE benchmark_tracks SET linked_analysis_id=? WHERE id=?',(analysis_id,track_id))
  if not cur.rowcount: raise HTTPException(404,'Benchmark track not found')
  row=c.execute('SELECT bt.*,a.file_name AS linked_file_name FROM benchmark_tracks bt LEFT JOIN analyses a ON a.id=bt.linked_analysis_id WHERE bt.id=?',(track_id,)).fetchone()
 return dict(row)


# --- V1.1.0 · YouTube Studio metric snapshots and descriptive association ---
_YT_FIELDS = ('views','impressions','impressions_ctr_pct','watch_time_hours','average_view_duration_seconds','average_percentage_viewed','likes','comments','shares','subscribers_gained')

def _save_youtube_snapshot(item, source='manual', filename='', notes='', owner_user_id=None):
    now=datetime.now(timezone.utc).isoformat()
    with conn() as c:
        if owner_user_id:
            from .ownership import require_owner_column, require_owned_record, OwnershipSchemaUnavailable, OwnedResourceNotFound
            try:
                require_owner_column(c,'youtube_videos')
                require_owner_column(c,'youtube_metric_snapshots')
                if item.get('benchmark_track_id') is not None:
                    require_owned_record(c,'benchmark_tracks',item['benchmark_track_id'],owner_user_id)
            except OwnershipSchemaUnavailable as exc:
                raise HTTPException(503,'Account ownership schema is not ready.') from exc
            except OwnedResourceNotFound:
                raise HTTPException(404,'Benchmark track not found')
        elif item.get('benchmark_track_id') is not None:
            if not c.execute('SELECT id FROM benchmark_tracks WHERE id=?',(item['benchmark_track_id'],)).fetchone():
                raise HTTPException(404,'Benchmark track not found')
        existing=c.execute('SELECT id,benchmark_track_id,owner_user_id FROM youtube_videos WHERE video_id=?',(item['video_id'],)).fetchone() if owner_user_id else c.execute('SELECT id,benchmark_track_id FROM youtube_videos WHERE video_id=?',(item['video_id'],)).fetchone()
        if existing:
            if owner_user_id and existing['owner_user_id'] != owner_user_id:
                raise HTTPException(404,'YouTube video not found')
            track_id=item.get('benchmark_track_id') if item.get('benchmark_track_id') is not None else existing['benchmark_track_id']
            try:
                if owner_user_id:
                    c.execute('UPDATE youtube_videos SET benchmark_track_id=?,video_title=?,updated_at=? WHERE video_id=? AND owner_user_id=?',(track_id,item.get('video_title') or '',now,item['video_id'],owner_user_id))
                else:
                    c.execute('UPDATE youtube_videos SET benchmark_track_id=?,video_title=?,updated_at=? WHERE video_id=?',(track_id,item.get('video_title') or '',now,item['video_id']))
            except sqlite3.IntegrityError:
                raise HTTPException(409,'This benchmark track is already linked to another YouTube video')
        else:
            try:
                if owner_user_id:
                    c.execute('INSERT INTO youtube_videos(video_id,benchmark_track_id,video_title,created_at,updated_at,owner_user_id) VALUES(?,?,?,?,?,?)',(item['video_id'],item.get('benchmark_track_id'),item.get('video_title') or '',now,now,owner_user_id))
                else:
                    c.execute('INSERT INTO youtube_videos(video_id,benchmark_track_id,video_title,created_at,updated_at) VALUES(?,?,?,?,?)',(item['video_id'],item.get('benchmark_track_id'),item.get('video_title') or '',now,now))
            except sqlite3.IntegrityError:
                raise HTTPException(409,'This benchmark track is already linked to another YouTube video')
        columns=','.join(_YT_FIELDS); values=','.join('?' for _ in _YT_FIELDS)
        params=[item.get(k) for k in _YT_FIELDS]
        updates=','.join(k+'=excluded.'+k for k in _YT_FIELDS)
        if owner_user_id:
            sql=(f'INSERT INTO youtube_metric_snapshots(video_id,snapshot_date,{columns},data_source,source_file_name,notes,created_at,owner_user_id) VALUES(?,?,{values},?,?,?,?,?) ON CONFLICT(video_id,snapshot_date) DO UPDATE SET '+updates+',data_source=excluded.data_source,source_file_name=excluded.source_file_name,notes=excluded.notes,created_at=excluded.created_at WHERE youtube_metric_snapshots.owner_user_id=excluded.owner_user_id')
            args=[item['video_id'],item['snapshot_date'],*params,source,filename,notes,now,owner_user_id]
        else:
            sql=(f'INSERT INTO youtube_metric_snapshots(video_id,snapshot_date,{columns},data_source,source_file_name,notes,created_at) VALUES(?,?,{values},?,?,?,?) ON CONFLICT(video_id,snapshot_date) DO UPDATE SET '+updates+',data_source=excluded.data_source,source_file_name=excluded.source_file_name,notes=excluded.notes,created_at=excluded.created_at')
            args=[item['video_id'],item['snapshot_date'],*params,source,filename,notes,now]
        c.execute(sql,args)
        query='SELECT * FROM youtube_metric_snapshots WHERE video_id=? AND snapshot_date=?'; args=[item['video_id'],item['snapshot_date']]
        if owner_user_id: query+=' AND owner_user_id=?'; args.append(owner_user_id)
        row=c.execute(query,args).fetchone()
        if row is None: raise HTTPException(404,'YouTube snapshot not found')
        return dict(row)

@app.post('/api/youtube/snapshots')
def create_youtube_snapshot(payload:dict,request:Request):
    try: item=normalize_snapshot(payload)
    except ValueError as exc: raise HTTPException(400,str(exc))
    return _save_youtube_snapshot(item,notes=str(payload.get('notes') or '')[:4000],owner_user_id=_request_owner(request))

@app.post('/api/youtube/import-csv')
def import_youtube_csv(request:Request,file:UploadFile=File(...)):
    if not file.filename or not file.filename.lower().endswith('.csv'): raise HTTPException(400,'Upload a CSV file exported from YouTube Studio')
    raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,'CSV file exceeds 5 MB')
    try: rows=parse_youtube_csv(raw.decode('utf-8-sig'))
    except (UnicodeDecodeError,ValueError) as exc: raise HTTPException(400,str(exc))
    mapped_tracks=[item['benchmark_track_id'] for item in rows if item.get('benchmark_track_id') is not None]
    if len(mapped_tracks)!=len(set(mapped_tracks)): raise HTTPException(409,'CSV maps more than one video to the same benchmark track')
    with conn() as c:
        for item in rows:
            track_id=item.get('benchmark_track_id')
            if track_id is not None:
                conflict=c.execute('SELECT video_id FROM youtube_videos WHERE benchmark_track_id=? AND video_id<>?',(track_id,item['video_id'])).fetchone()
                if conflict: raise HTTPException(409,f'Benchmark track {track_id} is already linked to another video')
    imported=[]
    for item in rows: imported.append(_save_youtube_snapshot(item,source='youtube_studio_csv',filename=file.filename,owner_user_id=_request_owner(request)))
    return {'imported':len(imported),'source_file_name':file.filename,'snapshots':imported,
            'note':'Imported values are researcher-provided YouTube Studio exports; cumulative snapshots must not be summed.'}

@app.get('/api/youtube/videos')
def list_youtube_videos(request:Request):
    owner=_request_owner(request)
    with conn() as c:
        query='''SELECT v.*,bt.year,bt.title AS benchmark_title,bt.role,
          (SELECT COUNT(*) FROM youtube_metric_snapshots s WHERE s.video_id=v.video_id) AS snapshot_count,
          (SELECT MAX(snapshot_date) FROM youtube_metric_snapshots s WHERE s.video_id=v.video_id) AS latest_snapshot
          FROM youtube_videos v LEFT JOIN benchmark_tracks bt ON bt.id=v.benchmark_track_id'''
        args=()
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try:
                require_owner_column(c,'youtube_videos')
                require_owner_column(c,'youtube_metric_snapshots')
            except OwnershipSchemaUnavailable as exc:
                raise HTTPException(503,'Account ownership schema is not ready.') from exc
            query+=' WHERE v.owner_user_id=?'; args=(owner,)
        query+=' ORDER BY v.id'
        rows=c.execute(query,args).fetchall()
    return [dict(x) for x in rows]

@app.get('/api/youtube/benchmarks/{set_id}/report')
def youtube_benchmark_report(set_id:int,request:Request=None):
    audio=_benchmark_report(set_id,request)
    owner=_request_owner(request)
    with conn() as c:
        query="""SELECT v.video_id,v.video_title,v.benchmark_track_id,s.* FROM youtube_videos v
          JOIN youtube_metric_snapshots s ON s.video_id=v.video_id
          JOIN benchmark_tracks bt ON bt.id=v.benchmark_track_id
          WHERE bt.benchmark_set_id=? AND s.snapshot_date=(SELECT MAX(s2.snapshot_date) FROM youtube_metric_snapshots s2 WHERE s2.video_id=v.video_id)"""
        args=[set_id]
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try:
                require_owner_column(c,'youtube_videos'); require_owner_column(c,'youtube_metric_snapshots')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            query+=' AND v.owner_user_id=? AND s.owner_user_id=?'; args.extend([owner,owner])
        query+=' ORDER BY bt.year'
        rows=c.execute(query,args).fetchall()
    snapshots={int(x['benchmark_track_id']):dict(x) for x in rows}
    tracks=[]; pairs=[]
    for track in audio['tracks']:
        snap=snapshots.get(int(track['id']))
        item={'track_id':track['id'],'year':track['year'],'title':track['title'],'role':track['role'],
              'analysis_available':track['analysis_available'],'video_linked':bool(snap),'youtube_snapshot':snap,
              'audio_measurements':track['measurements']}
        if snap and track['analysis_available']:
            for audio_metric in ('integrated_lufs_ebu_r128','rms_dbfs','crest_factor_db','spectral_centroid_hz_mean','estimated_tempo_bpm'):
                audio_value=track['measurements'].get(audio_metric)
                if not isinstance(audio_value,(int,float)): continue
                for youtube_metric in ('views','watch_time_hours','average_view_duration_seconds','average_percentage_viewed','impressions_ctr_pct'):
                    youtube_value=snap.get(youtube_metric)
                    if isinstance(youtube_value,(int,float)):
                        pairs.append({'audio_metric':audio_metric,'youtube_metric':youtube_metric,'track_id':track['id'],'year':track['year'],'audio_value':audio_value,'youtube_value':youtube_value})
        tracks.append(item)
    associations=[]
    pair_keys=sorted({(p['audio_metric'],p['youtube_metric']) for p in pairs})
    for audio_metric,youtube_metric in pair_keys:
        subset=[p for p in pairs if p['audio_metric']==audio_metric and p['youtube_metric']==youtube_metric]
        r=pearson([float(p['audio_value']) for p in subset],[float(p['youtube_value']) for p in subset])
        associations.append({'audio_metric':audio_metric,'youtube_metric':youtube_metric,'n':len(subset),'pearson_r':r,
          'status':'descriptive_association_only' if r is not None else 'insufficient_or_constant_data','pairs':subset})
    return {'benchmark_set':audio['benchmark_set'],'generated_at':datetime.now(timezone.utc).isoformat(),
      'summary':{'tracks_total':len(tracks),'videos_linked':sum(t['video_linked'] for t in tracks),
        'tracks_with_audio_and_youtube':sum(t['video_linked'] and t['analysis_available'] for t in tracks)},
      'tracks':tracks,'associations':associations,'method_notes':[
        'Only the latest dated snapshot per linked video is used; cumulative snapshots are not summed.',
        'YouTube Studio metrics are researcher-supplied exports and may depend on date range, filters, attribution and reporting definitions.',
        'Pearson associations are descriptive, require at least three paired tracks and do not establish causation.',
        'Views are not a normalized exposure measure; compare videos with attention to publication age, promotion, audience, geography and reporting window.',
        'No missing values are imputed. Tracks without a video link or audio analysis remain unpaired.' ]}

@app.get('/api/youtube/benchmarks/{set_id}/report.csv')
def youtube_benchmark_report_csv(set_id:int,request:Request=None):
    data=youtube_benchmark_report(set_id,request); output=io.StringIO(); w=csv.writer(output)
    w.writerow(['year','track','role','video_id','snapshot_date','audio_analysis_available',*_YT_FIELDS])
    for t in data['tracks']:
        s=t['youtube_snapshot'] or {}
        w.writerow([t['year'],t['title'],t['role'],s.get('video_id',''),s.get('snapshot_date',''),t['analysis_available'],*[s.get(k) for k in _YT_FIELDS]])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename=tnmaa_youtube_benchmark_{set_id}_v1_1_0.csv'})

# --- V1.2.0 · Paid YouTube campaign research (separate from Studio snapshots) ---
@app.post('/api/youtube-ads/import-csv')
def import_youtube_ads_csv(file:UploadFile=File(...),request:Request=None):
    if not file.filename or not file.filename.lower().endswith('.csv'):
        raise HTTPException(400,'Upload a Google Ads campaign CSV file')
    raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,'CSV file exceeds 5 MB')
    try: rows=parse_ads_csv(raw.decode('utf-8-sig'))
    except UnicodeDecodeError: raise HTTPException(400,'CSV must use UTF-8 encoding')
    except ValueError as exc: raise HTTPException(400,str(exc))
    owner=_request_owner(request); saved=[]; now=datetime.now(timezone.utc).isoformat()
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_ad_campaign_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
        for item in rows:
            if owner:
                c.execute("""INSERT INTO youtube_ad_campaign_daily
                  (campaign_id,campaign_name,video_id,report_date,impressions,clicks,cost,currency_code,video_views,conversions,source_file_name,created_at,owner_user_id)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(campaign_id,report_date,video_id) DO UPDATE SET
                  campaign_name=excluded.campaign_name,impressions=excluded.impressions,clicks=excluded.clicks,cost=excluded.cost,
                  currency_code=excluded.currency_code,video_views=excluded.video_views,conversions=excluded.conversions,
                  source_file_name=excluded.source_file_name,created_at=excluded.created_at
                  WHERE youtube_ad_campaign_daily.owner_user_id=excluded.owner_user_id""",
                  (item['campaign_id'],item['campaign_name'],item.get('video_id') or '',item['report_date'],item.get('impressions'),item.get('clicks'),item.get('cost'),item.get('currency_code'),item.get('video_views'),item.get('conversions'),file.filename[:255],now,owner))
                if c.execute('SELECT changes()').fetchone()[0] == 0: raise HTTPException(409,'This ad-campaign key already exists under another account; data was not overwritten.')
            else:
                c.execute("""INSERT INTO youtube_ad_campaign_daily
                  (campaign_id,campaign_name,video_id,report_date,impressions,clicks,cost,currency_code,video_views,conversions,source_file_name,created_at)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(campaign_id,report_date,video_id) DO UPDATE SET
                  campaign_name=excluded.campaign_name,impressions=excluded.impressions,clicks=excluded.clicks,cost=excluded.cost,
                  currency_code=excluded.currency_code,video_views=excluded.video_views,conversions=excluded.conversions,
                  source_file_name=excluded.source_file_name,created_at=excluded.created_at""",
                  (item['campaign_id'],item['campaign_name'],item.get('video_id') or '',item['report_date'],item.get('impressions'),item.get('clicks'),item.get('cost'),item.get('currency_code'),item.get('video_views'),item.get('conversions'),file.filename[:255],now))
            saved.append(item)
    return {'imported':len(saved),'campaign_ids':sorted({x['campaign_id'] for x in saved}),
      'source_file_name':file.filename,'source':'researcher_supplied_paid_campaign_export',
      'note':'Paid campaign rows are stored separately from YouTube Studio snapshots. Cost is retained in the supplied currency; no currency conversion is performed.'}

@app.get('/api/youtube-ads/campaigns')
def list_youtube_ad_campaigns(request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        query="""SELECT campaign_id,MAX(campaign_name) AS campaign_name,COUNT(*) AS daily_rows,
          MIN(report_date) AS first_date,MAX(report_date) AS last_date,COUNT(DISTINCT currency_code) AS currencies FROM youtube_ad_campaign_daily"""
        args=()
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_ad_campaign_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            query+=' WHERE owner_user_id=?'; args=(owner,)
        rows=c.execute(query+' GROUP BY campaign_id ORDER BY campaign_name,campaign_id',args).fetchall()
    return [dict(x) for x in rows]

@app.post('/api/youtube-ads/campaigns/{campaign_id}/phase-report')
def youtube_ad_campaign_phase_report(campaign_id:str,payload:dict,request:Request=None):
    phases=payload.get('phases')
    if not isinstance(phases,dict) or 'during' not in phases or not ({'pre','post'} & set(phases)):
        raise HTTPException(400,"phases must include 'during' and at least one of 'pre' or 'post'")
    normalized={}
    for name in ('pre','during','post'):
        item=phases.get(name)
        if item is None: continue
        if not isinstance(item,dict): raise HTTPException(400,f'{name} phase must contain start_date and end_date')
        start=str(item.get('start_date') or ''); end=str(item.get('end_date') or '')
        try:
            start=datetime.strptime(start,'%Y-%m-%d').date().isoformat(); end=datetime.strptime(end,'%Y-%m-%d').date().isoformat()
        except ValueError: raise HTTPException(400,f'{name} phase dates must use YYYY-MM-DD')
        if start>end: raise HTTPException(400,f'{name} phase start_date must not be after end_date')
        normalized[name]={'start_date':start,'end_date':end}
    ordered=sorted([(v['start_date'],v['end_date'],k) for k,v in normalized.items()])
    for left,right in zip(ordered,ordered[1:]):
        if right[0]<=left[1]: raise HTTPException(400,'Phase date ranges must not overlap')
    video_id=str(payload.get('video_id') or '').strip()
    owner=_request_owner(request)
    with conn() as c:
        query='SELECT * FROM youtube_ad_campaign_daily WHERE campaign_id=?'; args=[campaign_id]
        if video_id: query+=' AND video_id=?'; args.append(video_id)
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_ad_campaign_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            query+=' AND owner_user_id=?'; args.append(owner)
        rows=[dict(x) for x in c.execute(query+' ORDER BY report_date',args).fetchall()]
    if not rows: raise HTTPException(404,'No imported daily rows found for this campaign/video')
    phase_data={k:aggregate_phase(rows,v['start_date'],v['end_date']) for k,v in normalized.items()}
    metrics=('impressions','clicks','video_views','conversions','cost','ctr_pct','cpv','cpc')
    comparisons=[]; during=phase_data['during']
    for phase in ('pre','post'):
        if phase not in phase_data: continue
        base=phase_data[phase]; deltas={}
        for metric in metrics:
            a=base.get(metric); b=during.get(metric)
            deltas[metric]={'absolute_change':(b-a) if isinstance(a,(int,float)) and isinstance(b,(int,float)) else None,
              'percent_change':((b-a)/a*100) if isinstance(a,(int,float)) and isinstance(b,(int,float)) and a!=0 else None}
        comparisons.append({'comparison':f'{phase}_to_during','baseline_phase':phase,'target_phase':'during','changes':deltas})
    return {'campaign_id':campaign_id,'campaign_name':rows[-1].get('campaign_name'),
      'video_id':video_id or None,'generated_at':datetime.now(timezone.utc).isoformat(),
      'phases':phase_data,'comparisons':comparisons,
      'coverage':{'imported_daily_rows':len(rows),'first_imported_date':min(r['report_date'] for r in rows),'last_imported_date':max(r['report_date'] for r in rows)},
      'method_notes':[
        'Campaign metrics are paid-ad platform exports and are not merged with YouTube Studio snapshots.',
        'Phase totals sum daily rows within each explicitly supplied date window; rates are recomputed from aggregate numerators and denominators.',
        'Cost, CPC and CPV are reported only when cost is present and currency is consistent within the phase; no currency conversion is performed.',
        'Changes are descriptive and do not establish that the campaign caused changes in organic views, retention or subscribers.',
        'Campaign type, targeting, geography, attribution settings, budget, auction conditions and concurrent promotion may affect results.',
        'Missing days are not treated as zero; days_with_data counts dates represented in the imported file.' ]}

@app.get('/api/youtube-ads/campaigns/{campaign_id}/daily.csv')
def youtube_ad_campaign_daily_csv(campaign_id:str,request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        query='SELECT campaign_id,campaign_name,video_id,report_date,impressions,clicks,cost,currency_code,video_views,conversions,source_file_name FROM youtube_ad_campaign_daily WHERE campaign_id=?'; args=[campaign_id]
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_ad_campaign_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            query+=' AND owner_user_id=?'; args.append(owner)
        rows=c.execute(query+' ORDER BY report_date',args).fetchall()
    if not rows: raise HTTPException(404,'Campaign not found')
    output=io.StringIO(); w=csv.writer(output); w.writerow(rows[0].keys())
    for r in rows: w.writerow(list(r))
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f"attachment; filename=tnmaa_paid_campaign_{re.sub(r'[^A-Za-z0-9_.-]','_',campaign_id)}.csv"})

# --- V1.3.0 · Paid vs non-paid traffic-source impact research -----------------
@app.post('/api/youtube-impact/import-traffic-csv')
def import_youtube_traffic_source_csv(file:UploadFile=File(...),request:Request=None):
    if not file.filename or not file.filename.lower().endswith('.csv'):
        raise HTTPException(400,'Upload a YouTube Studio traffic-source CSV file')
    raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,'CSV file exceeds 5 MB')
    try: rows=parse_traffic_csv(raw.decode('utf-8-sig'))
    except UnicodeDecodeError: raise HTTPException(400,'CSV must use UTF-8 encoding')
    except ValueError as exc: raise HTTPException(400,str(exc))
    owner=_request_owner(request); now=datetime.now(timezone.utc).isoformat(); saved=0
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_traffic_source_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
        for x in rows:
            if owner:
                c.execute("""INSERT INTO youtube_traffic_source_daily
              (video_id,report_date,traffic_source,traffic_class,views,watch_time_hours,average_view_duration_seconds,subscribers_gained,impressions,impressions_ctr_pct,source_file_name,created_at,owner_user_id)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(video_id,report_date,traffic_source) DO UPDATE SET
              traffic_class=excluded.traffic_class,views=excluded.views,watch_time_hours=excluded.watch_time_hours,
              average_view_duration_seconds=excluded.average_view_duration_seconds,subscribers_gained=excluded.subscribers_gained,
              impressions=excluded.impressions,impressions_ctr_pct=excluded.impressions_ctr_pct,
              source_file_name=excluded.source_file_name,created_at=excluded.created_at
              WHERE youtube_traffic_source_daily.owner_user_id=excluded.owner_user_id""",
              (x['video_id'],x['report_date'],x['traffic_source'],x['traffic_class'],x.get('views'),x.get('watch_time_hours'),x.get('average_view_duration_seconds'),x.get('subscribers_gained'),x.get('impressions'),x.get('impressions_ctr_pct'),file.filename[:255],now,owner))
                if c.execute('SELECT changes()').fetchone()[0] == 0: raise HTTPException(409,'This traffic-source key already exists under another account; data was not overwritten.')
            else:
                c.execute("""INSERT INTO youtube_traffic_source_daily
                  (video_id,report_date,traffic_source,traffic_class,views,watch_time_hours,average_view_duration_seconds,subscribers_gained,impressions,impressions_ctr_pct,source_file_name,created_at)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(video_id,report_date,traffic_source) DO UPDATE SET
                  traffic_class=excluded.traffic_class,views=excluded.views,watch_time_hours=excluded.watch_time_hours,
                  average_view_duration_seconds=excluded.average_view_duration_seconds,subscribers_gained=excluded.subscribers_gained,
                  impressions=excluded.impressions,impressions_ctr_pct=excluded.impressions_ctr_pct,
                  source_file_name=excluded.source_file_name,created_at=excluded.created_at""",
                  (x['video_id'],x['report_date'],x['traffic_source'],x['traffic_class'],x.get('views'),x.get('watch_time_hours'),x.get('average_view_duration_seconds'),x.get('subscribers_gained'),x.get('impressions'),x.get('impressions_ctr_pct'),file.filename[:255],now))
            saved+=1
    return {'imported':saved,'video_ids':sorted({x['video_id'] for x in rows}),'source_file_name':file.filename,
      'classification_counts':{k:sum(1 for x in rows if x['traffic_class']==k) for k in ('paid_advertising','organic_youtube','non_paid_other','unknown')},
      'note':'Traffic-source classification uses a conservative YouTube-source allowlist. Unknown and other non-paid labels remain separate; inspect imported labels and the protocol before interpretation.'}

@app.get('/api/youtube-impact/traffic-template.csv')
def youtube_traffic_source_template():
    output=io.StringIO(); w=csv.writer(output)
    w.writerow(['Video ID','Date','Traffic source','Views','Watch time (hours)','Average view duration (seconds)','Subscribers gained','Impressions','Impressions click-through rate (%)'])
    w.writerow(['VIDEO_ID','2026-12-01','YouTube advertising',100,1.5,54,0,0,''])
    w.writerow(['VIDEO_ID','2026-12-01','YouTube search',250,3.2,46,2,1000,5.0])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=tnmaa_traffic_source_template_v1_3_0.csv'})

@app.get('/api/youtube-impact/videos')
def list_youtube_impact_videos(request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_traffic_source_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            rows=c.execute("""SELECT video_id,COUNT(*) AS daily_source_rows,MIN(report_date) AS first_date,MAX(report_date) AS last_date,
              COUNT(DISTINCT traffic_source) AS traffic_source_count FROM youtube_traffic_source_daily WHERE owner_user_id=?
              GROUP BY video_id ORDER BY video_id""",(owner,)).fetchall()
        else:
            rows=c.execute("""SELECT video_id,COUNT(*) AS daily_source_rows,MIN(report_date) AS first_date,MAX(report_date) AS last_date,
              COUNT(DISTINCT traffic_source) AS traffic_source_count FROM youtube_traffic_source_daily
              GROUP BY video_id ORDER BY video_id""").fetchall()
    return [dict(x) for x in rows]

@app.post('/api/youtube-impact/report')
def youtube_paid_vs_nonpaid_report(payload:dict,request:Request=None):
    video_id=str(payload.get('video_id') or '').strip(); campaign_id=str(payload.get('campaign_id') or '').strip()
    start=str(payload.get('start_date') or ''); end=str(payload.get('end_date') or '')
    if not video_id or not campaign_id: raise HTTPException(400,'video_id and campaign_id are required')
    try:
        start=datetime.strptime(start,'%Y-%m-%d').date().isoformat(); end=datetime.strptime(end,'%Y-%m-%d').date().isoformat()
    except ValueError: raise HTTPException(400,'start_date and end_date must use YYYY-MM-DD')
    if start>end: raise HTTPException(400,'start_date must not be after end_date')
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try:
                require_owner_column(c,'youtube_traffic_source_daily'); require_owner_column(c,'youtube_ad_campaign_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            traffic=[dict(x) for x in c.execute("""SELECT * FROM youtube_traffic_source_daily WHERE owner_user_id=? AND video_id=? AND report_date>=? AND report_date<=? ORDER BY report_date,traffic_source""",(owner,video_id,start,end)).fetchall()]
            ads=[dict(x) for x in c.execute("""SELECT * FROM youtube_ad_campaign_daily WHERE owner_user_id=? AND campaign_id=? AND video_id=? AND report_date>=? AND report_date<=? ORDER BY report_date""",(owner,campaign_id,video_id,start,end)).fetchall()]
        else:
            traffic=[dict(x) for x in c.execute("""SELECT * FROM youtube_traffic_source_daily WHERE video_id=? AND report_date>=? AND report_date<=? ORDER BY report_date,traffic_source""",(video_id,start,end)).fetchall()]
            ads=[dict(x) for x in c.execute("""SELECT * FROM youtube_ad_campaign_daily WHERE campaign_id=? AND video_id=? AND report_date>=? AND report_date<=? ORDER BY report_date""",(campaign_id,video_id,start,end)).fetchall()]
    if not traffic: raise HTTPException(404,'No traffic-source rows found for this video and date range')
    if not ads: raise HTTPException(404,'No paid campaign rows found for this campaign, video and date range')
    source_summary=summarize_sources(traffic)
    ad_summary=aggregate_phase(ads,start,end)
    return {'video_id':video_id,'campaign_id':campaign_id,'campaign_name':ads[-1].get('campaign_name'),
      'period':{'start_date':start,'end_date':end},'traffic_sources':source_summary,
      'google_ads':ad_summary,
      'comparison':{'studio_paid_source_views':source_summary['paid_advertising']['views'],
        'google_ads_video_views':ad_summary.get('video_views'),
        'studio_youtube_organic_source_views':source_summary['organic_youtube']['views'],
        'studio_youtube_organic_watch_time_hours':source_summary['organic_youtube']['watch_time_hours'],
        'studio_youtube_organic_subscribers_gained':source_summary['organic_youtube']['subscribers_gained'],
        'studio_other_non_paid_source_views':source_summary['non_paid_other']['views']},
      'coverage':{'traffic_source_rows':len(traffic),'paid_campaign_rows':len(ads),
        'traffic_source_dates':len({x['report_date'] for x in traffic}),'campaign_dates':len({x['report_date'] for x in ads}),
        'unknown_source_rows':source_summary['coverage']['unknown_rows']},
      'method_notes':[
        'Only labels explicitly indicating advertising/paid/promoted are counted as paid_advertising. Recognized YouTube discovery/navigation sources are classified as organic_youtube; other named non-paid sources and unknown labels remain separate.',
        'The organic_youtube class is a conservative allowlist of recognized YouTube sources; review each source label and the Studio report configuration before interpreting it as organic reach.',
        'Google Ads video views and YouTube Studio traffic-source views are separate platform exports with potentially different definitions and attribution; they are shown side by side, not added or assumed equal.',
        'The report is descriptive and cannot establish that paid advertising caused a change in non-paid views, watch time, retention or subscribers.',
        'Missing dates are not treated as zero. Cost and rates are shown only when currency and required denominators are consistent.' ]}

@app.get('/api/youtube-impact/traffic.csv')
def youtube_traffic_source_export(video_id:str,request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_traffic_source_daily')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            rows=c.execute("""SELECT video_id,report_date,traffic_source,traffic_class,views,watch_time_hours,average_view_duration_seconds,subscribers_gained,impressions,impressions_ctr_pct,source_file_name FROM youtube_traffic_source_daily WHERE owner_user_id=? AND video_id=? ORDER BY report_date,traffic_source""",(owner,video_id)).fetchall()
        else:
            rows=c.execute("""SELECT video_id,report_date,traffic_source,traffic_class,views,watch_time_hours,average_view_duration_seconds,subscribers_gained,impressions,impressions_ctr_pct,source_file_name FROM youtube_traffic_source_daily WHERE video_id=? ORDER BY report_date,traffic_source""",(video_id,)).fetchall()
    if not rows: raise HTTPException(404,'No traffic-source records found')
    output=io.StringIO(); w=csv.writer(output); w.writerow(rows[0].keys())
    for r in rows: w.writerow(list(r))
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename=tnmaa_traffic_sources_{re.sub(r"[^A-Za-z0-9_.-]","_",video_id)}.csv'})

# --- V1.4.0 · Audience retention and viewer-behaviour curve research ---------
@app.post('/api/youtube-retention/import-csv')
def import_youtube_retention_csv(file:UploadFile=File(...),request:Request=None):
    if not file.filename or not file.filename.lower().endswith('.csv'):
        raise HTTPException(400,'Upload a researcher-prepared audience-retention CSV file')
    raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,'CSV file exceeds 5 MB')
    try: rows=parse_retention_csv(raw.decode('utf-8-sig'))
    except UnicodeDecodeError: raise HTTPException(400,'CSV must use UTF-8 encoding')
    except ValueError as exc: raise HTTPException(400,str(exc))
    owner=_request_owner(request); now=datetime.now(timezone.utc).isoformat(); saved=0
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_retention_points')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
        for x in rows:
            if owner:
                c.execute("""INSERT INTO youtube_retention_points
              (video_id,video_time_seconds,retention_pct,relative_retention_pct,segment_label,sample_type,source_file_name,created_at,owner_user_id)
              VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(video_id,video_time_seconds,sample_type) DO UPDATE SET
              retention_pct=excluded.retention_pct,relative_retention_pct=excluded.relative_retention_pct,
              segment_label=excluded.segment_label,source_file_name=excluded.source_file_name,created_at=excluded.created_at
              WHERE youtube_retention_points.owner_user_id=excluded.owner_user_id""",
              (x['video_id'],x['video_time_seconds'],x['retention_pct'],x.get('relative_retention_pct'),x.get('segment_label') or '',x.get('sample_type') or '',file.filename[:255],now,owner))
                if c.execute('SELECT changes()').fetchone()[0] == 0: raise HTTPException(409,'This retention-point key already exists under another account; data was not overwritten.')
            else:
                c.execute("""INSERT INTO youtube_retention_points
                  (video_id,video_time_seconds,retention_pct,relative_retention_pct,segment_label,sample_type,source_file_name,created_at)
                  VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(video_id,video_time_seconds,sample_type) DO UPDATE SET
                  retention_pct=excluded.retention_pct,relative_retention_pct=excluded.relative_retention_pct,
                  segment_label=excluded.segment_label,source_file_name=excluded.source_file_name,created_at=excluded.created_at""",
                  (x['video_id'],x['video_time_seconds'],x['retention_pct'],x.get('relative_retention_pct'),x.get('segment_label') or '',x.get('sample_type') or '',file.filename[:255],now))
            saved+=1
    return {'imported':saved,'video_ids':sorted({x['video_id'] for x in rows}),
      'sample_types':sorted({x.get('sample_type') or '' for x in rows}),
      'source_file_name':file.filename,
      'note':'Imported curve points are researcher-supplied. Inspect the metric definition, sampling method and source export before interpreting the report.'}

@app.get('/api/youtube-retention/template.csv')
def youtube_retention_template():
    output=io.StringIO(); w=csv.writer(output)
    w.writerow(['Video ID','Video time seconds','Audience retention (%)','Relative retention (%)','Segment label','Sample type'])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=tnmaa_audience_retention_template_v1_4_0.csv'})

@app.get('/api/youtube-retention/videos')
def list_youtube_retention_videos(request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_retention_points')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            rows=c.execute("""SELECT video_id,sample_type,COUNT(*) AS point_count,MIN(video_time_seconds) AS first_time_seconds,
              MAX(video_time_seconds) AS last_time_seconds,MAX(source_file_name) AS source_file_name
              FROM youtube_retention_points WHERE owner_user_id=? GROUP BY video_id,sample_type ORDER BY video_id,sample_type""",(owner,)).fetchall()
        else:
            rows=c.execute("""SELECT video_id,sample_type,COUNT(*) AS point_count,MIN(video_time_seconds) AS first_time_seconds,
              MAX(video_time_seconds) AS last_time_seconds,MAX(source_file_name) AS source_file_name
              FROM youtube_retention_points GROUP BY video_id,sample_type ORDER BY video_id,sample_type""").fetchall()
    return [dict(x) for x in rows]

@app.get('/api/youtube-retention/report')
def youtube_retention_report(video_id:str,sample_type:str='',request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_retention_points')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            rows=[dict(x) for x in c.execute("""SELECT video_id,video_time_seconds,retention_pct,relative_retention_pct,segment_label,sample_type,source_file_name
              FROM youtube_retention_points WHERE owner_user_id=? AND video_id=? AND sample_type=? ORDER BY video_time_seconds""",(owner,video_id,sample_type)).fetchall()]
        else:
            rows=[dict(x) for x in c.execute("""SELECT video_id,video_time_seconds,retention_pct,relative_retention_pct,segment_label,sample_type,source_file_name
              FROM youtube_retention_points WHERE video_id=? AND sample_type=? ORDER BY video_time_seconds""",(video_id,sample_type)).fetchall()]
    if not rows: raise HTTPException(404,'No retention curve points found for this video and sample type')
    try: result=analyze_retention_points(rows)
    except ValueError as exc: raise HTTPException(422,str(exc))
    return {'video_id':video_id,'sample_type':sample_type,'source_file_names':sorted({x['source_file_name'] for x in rows}),
      'analysis':result}

@app.get('/api/youtube-retention/points.csv')
def youtube_retention_points_csv(video_id:str,sample_type:str='',request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_retention_points')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            rows=c.execute("""SELECT video_id,video_time_seconds,retention_pct,relative_retention_pct,segment_label,sample_type,source_file_name
              FROM youtube_retention_points WHERE owner_user_id=? AND video_id=? AND sample_type=? ORDER BY video_time_seconds""",(owner,video_id,sample_type)).fetchall()
        else:
            rows=c.execute("""SELECT video_id,video_time_seconds,retention_pct,relative_retention_pct,segment_label,sample_type,source_file_name
              FROM youtube_retention_points WHERE video_id=? AND sample_type=? ORDER BY video_time_seconds""",(video_id,sample_type)).fetchall()
    if not rows: raise HTTPException(404,'No retention curve points found')
    output=io.StringIO(); w=csv.writer(output); w.writerow(rows[0].keys())
    for r in rows: w.writerow(list(r))
    from fastapi.responses import StreamingResponse
    safe=re.sub(r'[^A-Za-z0-9_.-]','_',video_id)
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename=tnmaa_retention_{safe}.csv'})

# --- V1.5.0 · Musical structure × audience-retention alignment --------------
@app.post('/api/youtube-structure-retention/import-csv')
def import_youtube_music_sections_csv(file:UploadFile=File(...),request:Request=None):
    if not file.filename or not file.filename.lower().endswith('.csv'):
        raise HTTPException(400,'Upload a researcher-prepared musical-sections CSV file')
    raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,'CSV file exceeds 5 MB')
    try: rows=parse_music_sections_csv(raw.decode('utf-8-sig'))
    except UnicodeDecodeError: raise HTTPException(400,'CSV must use UTF-8 encoding')
    except ValueError as exc: raise HTTPException(400,str(exc))
    owner=_request_owner(request); now=datetime.now(timezone.utc).isoformat(); saved=0
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_music_sections')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
        for x in rows:
            if owner:
                c.execute("""INSERT INTO youtube_music_sections
              (video_id,section_label,start_seconds,end_seconds,sample_type,mean_lufs,rms_dbfs,spectral_centroid_hz,tempo_bpm,energy,source_file_name,created_at,owner_user_id)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(video_id,start_seconds,sample_type) DO UPDATE SET
              section_label=excluded.section_label,end_seconds=excluded.end_seconds,mean_lufs=excluded.mean_lufs,
              rms_dbfs=excluded.rms_dbfs,spectral_centroid_hz=excluded.spectral_centroid_hz,tempo_bpm=excluded.tempo_bpm,
              energy=excluded.energy,source_file_name=excluded.source_file_name,created_at=excluded.created_at
              WHERE youtube_music_sections.owner_user_id=excluded.owner_user_id""",
              (x['video_id'],x['section_label'],x['start_seconds'],x['end_seconds'],x.get('sample_type') or '',x.get('mean_lufs'),x.get('rms_dbfs'),x.get('spectral_centroid_hz'),x.get('tempo_bpm'),x.get('energy'),file.filename[:255],now,owner))
                if c.execute('SELECT changes()').fetchone()[0] == 0: raise HTTPException(409,'This music-section key already exists under another account; data was not overwritten.')
            else:
                c.execute("""INSERT INTO youtube_music_sections
                  (video_id,section_label,start_seconds,end_seconds,sample_type,mean_lufs,rms_dbfs,spectral_centroid_hz,tempo_bpm,energy,source_file_name,created_at)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(video_id,start_seconds,sample_type) DO UPDATE SET
                  section_label=excluded.section_label,end_seconds=excluded.end_seconds,mean_lufs=excluded.mean_lufs,
                  rms_dbfs=excluded.rms_dbfs,spectral_centroid_hz=excluded.spectral_centroid_hz,tempo_bpm=excluded.tempo_bpm,
                  energy=excluded.energy,source_file_name=excluded.source_file_name,created_at=excluded.created_at""",
                  (x['video_id'],x['section_label'],x['start_seconds'],x['end_seconds'],x.get('sample_type') or '',x.get('mean_lufs'),x.get('rms_dbfs'),x.get('spectral_centroid_hz'),x.get('tempo_bpm'),x.get('energy'),file.filename[:255],now))
            saved+=1
    return {'imported':saved,'video_ids':sorted({x['video_id'] for x in rows}),
      'sample_types':sorted({x.get('sample_type') or '' for x in rows}),'source_file_name':file.filename,
      'note':'Section boundaries and optional audio descriptors are researcher-supplied; no automatic music-structure detection is performed.'}

@app.get('/api/youtube-structure-retention/template.csv')
def youtube_music_sections_template():
    output=io.StringIO(); w=csv.writer(output)
    w.writerow(['Video ID','Section label','Start seconds','End seconds','Sample type','Mean LUFS','RMS dBFS','Spectral Centroid Hz','Tempo BPM','Energy'])
    from fastapi.responses import StreamingResponse
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=tnmaa_music_sections_retention_template_v1_5_0.csv'})

@app.get('/api/youtube-structure-retention/report')
def youtube_music_structure_retention_report(video_id:str,sample_type:str='',request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_retention_points'); require_owner_column(c,'youtube_music_sections')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            curves=[dict(x) for x in c.execute("""SELECT video_id,video_time_seconds,retention_pct,sample_type FROM youtube_retention_points
              WHERE owner_user_id=? AND video_id=? AND sample_type=? ORDER BY video_time_seconds""",(owner,video_id,sample_type)).fetchall()]
            sections=[dict(x) for x in c.execute("""SELECT video_id,section_label,start_seconds,end_seconds,sample_type,mean_lufs,rms_dbfs,
              spectral_centroid_hz,tempo_bpm,energy,source_file_name FROM youtube_music_sections
              WHERE owner_user_id=? AND video_id=? AND sample_type=? ORDER BY start_seconds""",(owner,video_id,sample_type)).fetchall()]
        else:
            curves=[dict(x) for x in c.execute("""SELECT video_id,video_time_seconds,retention_pct,sample_type FROM youtube_retention_points
              WHERE video_id=? AND sample_type=? ORDER BY video_time_seconds""",(video_id,sample_type)).fetchall()]
            sections=[dict(x) for x in c.execute("""SELECT video_id,section_label,start_seconds,end_seconds,sample_type,mean_lufs,rms_dbfs,
              spectral_centroid_hz,tempo_bpm,energy,source_file_name FROM youtube_music_sections
              WHERE video_id=? AND sample_type=? ORDER BY start_seconds""",(video_id,sample_type)).fetchall()]
    if not curves: raise HTTPException(404,'No retention curve points found for this video and sample type')
    if not sections: raise HTTPException(404,'No researcher-labelled musical sections found for this video and sample type')
    try: result=analyze_structure_retention(curves,sections)
    except ValueError as exc: raise HTTPException(422,str(exc))
    return {'video_id':video_id,'sample_type':sample_type,'section_source_files':sorted({x['source_file_name'] for x in sections}),
      'retention_source_files':sorted({x['source_file_name'] for x in curves if x.get('source_file_name')}),'analysis':result}

@app.get('/api/youtube-structure-retention/sections.csv')
def youtube_music_sections_export(video_id:str,sample_type:str='',request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            from .ownership import require_owner_column, OwnershipSchemaUnavailable
            try: require_owner_column(c,'youtube_music_sections')
            except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
            rows=c.execute("""SELECT video_id,section_label,start_seconds,end_seconds,sample_type,mean_lufs,rms_dbfs,
              spectral_centroid_hz,tempo_bpm,energy,source_file_name FROM youtube_music_sections
              WHERE owner_user_id=? AND video_id=? AND sample_type=? ORDER BY start_seconds""",(owner,video_id,sample_type)).fetchall()
        else:
            rows=c.execute("""SELECT video_id,section_label,start_seconds,end_seconds,sample_type,mean_lufs,rms_dbfs,
              spectral_centroid_hz,tempo_bpm,energy,source_file_name FROM youtube_music_sections
              WHERE video_id=? AND sample_type=? ORDER BY start_seconds""",(video_id,sample_type)).fetchall()
    if not rows: raise HTTPException(404,'No musical sections found')
    output=io.StringIO(); w=csv.writer(output); w.writerow(rows[0].keys())
    for r in rows: w.writerow(list(r))
    from fastapi.responses import StreamingResponse
    safe=re.sub(r'[^A-Za-z0-9_.-]','_',video_id)
    return StreamingResponse(iter([output.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename=tnmaa_music_sections_{safe}.csv'})

# --- Statistical Analysis & Research Intelligence (v0.4.3) --------------------
@app.post('/api/statistics/analyze')
def statistics_analysis(payload:dict,request:Request=None):
 owner=_request_owner(request)
 project_id=payload.get('project_id')
 analysis_ids=payload.get('analysis_ids')
 selected_metrics=payload.get('metrics')
 if project_id is not None and analysis_ids is not None:
  raise HTTPException(400,'Provide project_id or analysis_ids, not both')
 if project_id is not None:
  if not isinstance(project_id,int) or project_id<=0: raise HTTPException(400,'project_id must be a positive integer')
  with conn() as c:
   if owner:
    from .ownership import require_owner_column, OwnershipSchemaUnavailable
    try:
     require_owner_column(c,'projects'); require_owner_column(c,'project_analyses'); require_owner_column(c,'analyses')
    except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
    if not c.execute('SELECT 1 FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone(): raise HTTPException(404,'Project not found')
    rows=c.execute('SELECT a.id,a.file_name,a.result_json FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id AND a.owner_user_id=? WHERE pa.project_id=? AND pa.owner_user_id=? ORDER BY a.id',(owner,project_id,owner)).fetchall()
   else:
    if not c.execute('SELECT 1 FROM projects WHERE id=?',(project_id,)).fetchone(): raise HTTPException(404,'Project not found')
    rows=c.execute('SELECT a.id,a.file_name,a.result_json FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id WHERE pa.project_id=? ORDER BY a.id',(project_id,)).fetchall()
 elif analysis_ids is not None:
  if not isinstance(analysis_ids,list) or len(analysis_ids)<2 or len(analysis_ids)>500 or any(not isinstance(x,int) or x<=0 for x in analysis_ids):
   raise HTTPException(400,'analysis_ids must contain 2 to 500 positive integer IDs')
  ids=sorted(set(analysis_ids))
  if len(ids)<2: raise HTTPException(400,'At least two distinct analysis IDs are required')
  marks=','.join('?' for _ in ids)
  with conn() as c:
   if owner:
    from .ownership import require_owner_column, OwnershipSchemaUnavailable
    try: require_owner_column(c,'analyses')
    except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
    rows=c.execute(f'SELECT id,file_name,result_json FROM analyses WHERE owner_user_id=? AND id IN ({marks}) ORDER BY id',[owner,*ids]).fetchall()
   else:
    rows=c.execute(f'SELECT id,file_name,result_json FROM analyses WHERE id IN ({marks}) ORDER BY id',ids).fetchall()
 else:
  raise HTTPException(400,'Provide project_id or analysis_ids')
 if analysis_ids is not None and len(rows)!=len(set(analysis_ids)):
  found={r['id'] for r in rows}; missing=sorted(set(analysis_ids)-found)
  raise HTTPException(404,detail={'message':'One or more analyses were not found','missing_ids':missing})
 if len(rows)<2: raise HTTPException(400,'The selected project or list must contain at least two analyzed audio files')
 if selected_metrics is not None and (not isinstance(selected_metrics,list) or not selected_metrics or any(not isinstance(x,str) for x in selected_metrics)):
  raise HTTPException(400,'metrics must be a non-empty list of metric names')
 records=[{'id':r['id'],'file_name':r['file_name'],'result':json.loads(r['result_json'])} for r in rows]
 try:
  result=analyze_statistics(records,selected_metrics)
  result['project_id']=project_id
  result['analysis_scope']='project' if project_id is not None else 'selected_analyses'
  return result
 except ValueError as exc: raise HTTPException(422,str(exc))
 except Exception as exc: raise HTTPException(500,f'Statistical analysis failed: {exc}')

@app.get('/api/export.xlsx')
def export_xlsx(request:Request=None):
 try:
  import pandas as pd
  owner=_request_owner(request)
  with conn() as c:
   if owner:
    rows=c.execute('SELECT id,created_at,file_name,result_json FROM analyses WHERE owner_user_id=? ORDER BY id',(owner,)).fetchall()
    projects=c.execute("SELECT p.*,COUNT(pa.analysis_id) AS analysis_count,(SELECT COUNT(*) FROM analysis_sessions s WHERE s.project_id=p.id AND s.owner_user_id=?) AS session_count FROM projects p LEFT JOIN project_analyses pa ON pa.project_id=p.id AND pa.owner_user_id=? WHERE p.owner_user_id=? GROUP BY p.id ORDER BY p.id",(owner,owner,owner)).fetchall()
    sessions=c.execute("SELECT s.id,s.project_id,p.name AS project_name,s.title,s.purpose,s.notes,s.analysis_ids_json,s.created_at,s.updated_at FROM analysis_sessions s JOIN projects p ON p.id=s.project_id AND p.owner_user_id=? WHERE s.owner_user_id=? ORDER BY s.id",(owner,owner)).fetchall()
    benchmarks=c.execute("SELECT bs.name AS benchmark_set,bt.year,bt.title,bt.artist,bt.role,bt.declared_domain,bt.linked_analysis_id,a.file_name AS linked_file_name,bt.notes FROM benchmark_tracks bt JOIN benchmark_sets bs ON bs.id=bt.benchmark_set_id AND bs.owner_user_id=? LEFT JOIN analyses a ON a.id=bt.linked_analysis_id AND a.owner_user_id=? WHERE bt.owner_user_id=? ORDER BY bt.year",(owner,owner,owner)).fetchall()
   else:
    rows=c.execute('SELECT id,created_at,file_name,result_json FROM analyses ORDER BY id').fetchall()
    projects=c.execute("SELECT p.*,COUNT(pa.analysis_id) AS analysis_count,(SELECT COUNT(*) FROM analysis_sessions s WHERE s.project_id=p.id) AS session_count FROM projects p LEFT JOIN project_analyses pa ON pa.project_id=p.id GROUP BY p.id ORDER BY p.id").fetchall()
    sessions=c.execute("SELECT s.id,s.project_id,p.name AS project_name,s.title,s.purpose,s.notes,s.analysis_ids_json,s.created_at,s.updated_at FROM analysis_sessions s JOIN projects p ON p.id=s.project_id ORDER BY s.id").fetchall()
    benchmarks=c.execute("SELECT bs.name AS benchmark_set,bt.year,bt.title,bt.artist,bt.role,bt.declared_domain,bt.linked_analysis_id,a.file_name AS linked_file_name,bt.notes FROM benchmark_tracks bt JOIN benchmark_sets bs ON bs.id=bt.benchmark_set_id LEFT JOIN analyses a ON a.id=bt.linked_analysis_id ORDER BY bt.year").fetchall()
  if not rows and not projects: raise HTTPException(404,'No research data to export yet')
  flat=[]; bands=[]; advanced=[]
  for row in rows:
   d=json.loads(row['result_json']); base={'analysis_id':row['id'],'created_at':row['created_at'],'file_name':row['file_name']}
   base.update({k:v for k,v in d.items() if k not in ('frequency_bands','measurement_notes','advanced','user_section_annotations') and not isinstance(v,(dict,list))}); flat.append(base)
   for band,vals in d.get('frequency_bands',{}).items():
    if isinstance(vals,dict): bands.append({'analysis_id':row['id'],'file_name':row['file_name'],'band':band,**vals})
   adv=d.get('advanced',{})
   if adv:
    rhythm=adv.get('rhythm',{}) if isinstance(adv.get('rhythm'),dict) else {}
    key=adv.get('estimated_key',{}) if isinstance(adv.get('estimated_key'),dict) else {}
    arrangement=adv.get('arrangement_indicators',{}) if isinstance(adv.get('arrangement_indicators'),dict) else {}
    advanced.append({'analysis_id':row['id'],'file_name':row['file_name'],'estimated_key':key.get('key'),'key_profile_correlation':key.get('profile_correlation'),'bpm':rhythm.get('estimated_bpm'),'half_tempo':rhythm.get('half_tempo_bpm'),'double_tempo':rhythm.get('double_tempo_bpm'),'onset_count':rhythm.get('onset_count'),'percussive_to_harmonic_db':arrangement.get('percussive_to_harmonic_db')})
  buf=io.BytesIO()
  with pd.ExcelWriter(buf,engine='openpyxl') as w:
   pd.DataFrame(flat).to_excel(w,index=False,sheet_name='Core Analysis')
   pd.DataFrame(bands).to_excel(w,index=False,sheet_name='Frequency Bands')
   pd.DataFrame(advanced).to_excel(w,index=False,sheet_name='Advanced Features')
   pd.DataFrame([dict(x) for x in projects]).to_excel(w,index=False,sheet_name='Research Projects')
   session_rows=[]
   for x in sessions:
    z=dict(x); z['analysis_ids']=z.pop('analysis_ids_json'); session_rows.append(z)
   pd.DataFrame(session_rows).to_excel(w,index=False,sheet_name='Research Sessions')
   pd.DataFrame([dict(x) for x in benchmarks]).to_excel(w,index=False,sheet_name='Benchmark Dataset')
  from fastapi.responses import StreamingResponse
  buf.seek(0)
  return StreamingResponse(buf,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=TNMAA_Research_Data_v042.xlsx'})
 except HTTPException: raise
 except Exception as exc: raise HTTPException(500,str(exc))

@app.get('/api/reports/analysis/{analysis_id}.pdf')
def analysis_pdf_report(analysis_id:int,lang:str='en',request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner: row=c.execute('SELECT id,created_at,file_name,result_json FROM analyses WHERE id=? AND owner_user_id=?',(analysis_id,owner)).fetchone()
  else: row=c.execute('SELECT id,created_at,file_name,result_json FROM analyses WHERE id=?',(analysis_id,)).fetchone()
 if not row: raise HTTPException(404,'Analysis not found')
 result=json.loads(row['result_json']); result.update({'analysis_id':row['id'],'created_at':row['created_at']})
 try:
  from fastapi.responses import Response
  content=build_analysis_pdf(result,lang)
  return Response(content=content,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename=TNMAA_Analysis_{analysis_id}_Report.pdf'})
 except Exception as exc: raise HTTPException(500,f'PDF report generation failed: {exc}')

@app.get('/api/reports/project/{project_id}.pdf')
def project_pdf_report(project_id:int,lang:str='en',request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   project=c.execute('SELECT * FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone()
   rows=c.execute('SELECT a.id,a.created_at,a.file_name,a.result_json FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id AND a.owner_user_id=? WHERE pa.project_id=? AND pa.owner_user_id=? ORDER BY a.created_at,a.id',(owner,project_id,owner)).fetchall()
   sessions=c.execute('SELECT title,purpose,notes,created_at FROM analysis_sessions WHERE project_id=? AND owner_user_id=? ORDER BY created_at',(project_id,owner)).fetchall()
  else:
   project=c.execute('SELECT * FROM projects WHERE id=?',(project_id,)).fetchone()
   rows=c.execute('SELECT a.id,a.created_at,a.file_name,a.result_json FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id WHERE pa.project_id=? ORDER BY a.created_at,a.id',(project_id,)).fetchall()
   sessions=c.execute('SELECT title,purpose,notes,created_at FROM analysis_sessions WHERE project_id=? ORDER BY created_at',(project_id,)).fetchall()
  if not project: raise HTTPException(404,'Project not found')
  linked_ids=[r['id'] for r in rows]
  benchmarks=[]
  if linked_ids:
   marks=','.join('?' for _ in linked_ids)
   benchmarks=[dict(r) for r in c.execute(f'SELECT year,title,artist,role,linked_analysis_id FROM benchmark_tracks WHERE linked_analysis_id IN ({marks}) ORDER BY year',linked_ids).fetchall()]
 project_data=dict(project); project_data['report_generated_at']=_utc_now()
 analysis_data=[{'id':r['id'],'created_at':r['created_at'],'file_name':r['file_name'],'result':json.loads(r['result_json'])} for r in rows]
 try:
  from fastapi.responses import Response
  content=build_project_pdf(project_data,analysis_data,[dict(x) for x in sessions],benchmarks,lang)
  return Response(content=content,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename=TNMAA_Project_{project_id}_Academic_Report.pdf'})
 except Exception as exc: raise HTTPException(500,f'PDF report generation failed: {exc}')

@app.get('/api/export.csv')
def export_csv(project_id:int|None=None,request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if project_id is None:
   if owner: rows=c.execute('SELECT id,created_at,file_name,result_json FROM analyses WHERE owner_user_id=? ORDER BY id',(owner,)).fetchall()
   else: rows=c.execute('SELECT id,created_at,file_name,result_json FROM analyses ORDER BY id').fetchall()
   project_name='All_Analyses'
  else:
   if owner: project=c.execute('SELECT name FROM projects WHERE id=? AND owner_user_id=?',(project_id,owner)).fetchone()
   else: project=c.execute('SELECT name FROM projects WHERE id=?',(project_id,)).fetchone()
   if not project: raise HTTPException(404,'Project not found')
   if owner: rows=c.execute('SELECT a.id,a.created_at,a.file_name,a.result_json FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id AND a.owner_user_id=? WHERE pa.project_id=? AND pa.owner_user_id=? ORDER BY a.id',(owner,project_id,owner)).fetchall()
   else: rows=c.execute('SELECT a.id,a.created_at,a.file_name,a.result_json FROM project_analyses pa JOIN analyses a ON a.id=pa.analysis_id WHERE pa.project_id=? ORDER BY a.id',(project_id,)).fetchall()
   project_name=f'Project_{project_id}'
 if not rows: raise HTTPException(404,'No analyses available for CSV export')
 buf=io.StringIO(newline='')
 writer=csv.writer(buf)
 writer.writerow(['analysis_id','file_name','created_at_utc','feature','value','unit_or_interpretation'])
 for row in rows:
  result=json.loads(row['result_json'])
  for feature,value in _flatten_metrics(result):
   writer.writerow([row['id'],row['file_name'],row['created_at'],feature,value,'See TNMAA methodology notes; descriptive measure or estimate'])
 from fastapi.responses import Response
 payload='\ufeff'+buf.getvalue()
 return Response(content=payload,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename=TNMAA_{project_name}_Long_Format.csv'})

# --- Global music dataset taxonomy and recording provenance (v0.9.1) ------
MUSIC_TAXONOMY = {
 'regions': ['North Africa','Middle East','Sub-Saharan Africa','Europe','North America','Latin America','South Asia','East Asia','Southeast Asia','Oceania','Global/Hybrid'],
 'traditions': ['Tunisian','Maghrebi','Arabic','Middle Eastern','African','West African','Western art music','Western popular music','Latin','South Asian','East Asian','Global','Global fusion','Other/unspecified'],
 'genres': ['Malouf','Mezwed','Tunisian Shaabi','Tunisian Rap','Raï','Algerian Chaabi','Moroccan Chaabi','Arabic Pop','Khaliji','Levantine Pop','Afrobeat','Afropop','Amapiano','Highlife','Mbalax','Pop','Rock','Hip-Hop','Rap','R&B','Jazz','Blues','Classical','Baroque','Romantic','Contemporary Classical','EDM','House','Techno','Trap','Drum & Bass','Reggae','Salsa','Samba','Flamenco','Other/unspecified'],
 'instruments': [
  {'name':'Oud','family':'strings_plucked','traditions':['Tunisian','Maghrebi','Arabic']}, {'name':'Ney','family':'winds_woodwind','traditions':['Tunisian','Maghrebi','Arabic']},
  {'name':'Qanun','family':'strings_plucked','traditions':['Arabic','Middle Eastern']}, {'name':'Violin','family':'strings_bowed','traditions':['Global']},
  {'name':'Rebab / Rababa','family':'strings_bowed','traditions':['Maghrebi','Arabic','African']}, {'name':'Bendir','family':'percussion','traditions':['Tunisian','Maghrebi']},
  {'name':'Darbuka / Darbouka','family':'percussion','traditions':['Arabic','Maghrebi']}, {'name':'Mezwed bagpipe','family':'winds_woodwind','traditions':['Tunisian']},
  {'name':'Kora','family':'strings_plucked','traditions':['West African']}, {'name':'Balafon','family':'percussion','traditions':['West African']},
  {'name':'Talking Drum','family':'percussion','traditions':['West African']}, {'name':'Djembe','family':'percussion','traditions':['West African']},
  {'name':'Piano','family':'keyboard','traditions':['Global']}, {'name':'Acoustic guitar','family':'strings_plucked','traditions':['Global']},
  {'name':'Electric guitar','family':'strings_plucked','traditions':['Global']}, {'name':'Bass guitar','family':'strings_plucked','traditions':['Global']},
  {'name':'Drum kit','family':'percussion','traditions':['Global']}, {'name':'Saxophone','family':'winds_woodwind','traditions':['Global']},
  {'name':'Trumpet','family':'winds_brass','traditions':['Global']}, {'name':'Synthesizer','family':'electronic','traditions':['Global']},
  {'name':'Sampler','family':'electronic','traditions':['Global']}, {'name':'Drum machine','family':'electronic','traditions':['Global']}
 ],
 'rights_statuses': ['unknown','owned','public_domain','licensed','permission_pending','restricted']
}
RIGHTS_STATUSES=set(MUSIC_TAXONOMY['rights_statuses'])

def _save_recording_metadata(c, digest, partition, metadata):
    status=(metadata.get('rights_status') or 'unknown').strip().lower()
    if status not in RIGHTS_STATUSES: raise HTTPException(400,'Invalid rights_status')
    year_raw=(metadata.get('recording_year') or '').strip()
    year=int(year_raw) if year_raw else None
    if year is not None and not (1000 <= year <= 2100): raise HTTPException(400,'recording_year must be between 1000 and 2100')
    now=_utc_now()
    fields=['recording_title','artist_or_performer','country','region','tradition','genre','subgenre']
    values=[(metadata.get(k) or '').strip() for k in fields]
    values += [year,(metadata.get('source_reference') or '').strip(),status,(metadata.get('license_name') or '').strip(),(metadata.get('metadata_notes') or '').strip(),now,now]
    owner=metadata.get('owner_user_id')
    if owner:
        c.execute("INSERT INTO dataset_recording_metadata(file_sha256,dataset_partition,recording_title,artist_or_performer,country,region,tradition,genre,subgenre,recording_year,source_reference,rights_status,license_name,notes,created_at,updated_at,owner_user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(file_sha256,dataset_partition) DO UPDATE SET recording_title=excluded.recording_title,artist_or_performer=excluded.artist_or_performer,country=excluded.country,region=excluded.region,tradition=excluded.tradition,genre=excluded.genre,subgenre=excluded.subgenre,recording_year=excluded.recording_year,source_reference=excluded.source_reference,rights_status=excluded.rights_status,license_name=excluded.license_name,notes=excluded.notes,updated_at=excluded.updated_at,owner_user_id=excluded.owner_user_id", [digest,partition,*values,owner])
    else:
        c.execute("INSERT INTO dataset_recording_metadata(file_sha256,dataset_partition,recording_title,artist_or_performer,country,region,tradition,genre,subgenre,recording_year,source_reference,rights_status,license_name,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(file_sha256,dataset_partition) DO UPDATE SET recording_title=excluded.recording_title,artist_or_performer=excluded.artist_or_performer,country=excluded.country,region=excluded.region,tradition=excluded.tradition,genre=excluded.genre,subgenre=excluded.subgenre,recording_year=excluded.recording_year,source_reference=excluded.source_reference,rights_status=excluded.rights_status,license_name=excluded.license_name,notes=excluded.notes,updated_at=excluded.updated_at", [digest,partition,*values])

@app.get('/api/dataset/music-taxonomy')
def get_music_taxonomy(): return MUSIC_TAXONOMY

@app.get('/api/dataset/recording-metadata')
def list_recording_metadata(partition: str = '',request:Request=None):
    if partition and partition not in ('training','external_test'): raise HTTPException(400,'partition must be training or external_test')
    owner=_request_owner(request)
    with conn() as c:
        if owner:
            query='SELECT * FROM dataset_recording_metadata WHERE owner_user_id=?'+(' AND dataset_partition=?' if partition else '')+' ORDER BY updated_at DESC'
            params=(owner,partition) if partition else (owner,)
        else:
            query='SELECT * FROM dataset_recording_metadata'+(' WHERE dataset_partition=?' if partition else '')+' ORDER BY updated_at DESC'
            params=(partition,) if partition else ()
        rows=c.execute(query,params).fetchall()
    return [dict(r) for r in rows]

@app.get('/api/dataset/recording-metadata.csv')
def export_recording_metadata_csv(request:Request=None):
    owner=_request_owner(request)
    with conn() as c:
        if owner: rows=c.execute('SELECT * FROM dataset_recording_metadata WHERE owner_user_id=? ORDER BY dataset_partition,country,genre,recording_title',(owner,)).fetchall()
        else: rows=c.execute('SELECT * FROM dataset_recording_metadata ORDER BY dataset_partition,country,genre,recording_title').fetchall()
    if not rows: raise HTTPException(404,'No recording provenance metadata is available yet')
    cols=['file_sha256','dataset_partition','recording_title','artist_or_performer','country','region','tradition','genre','subgenre','recording_year','source_reference','rights_status','license_name','notes','created_at','updated_at']
    buf=io.StringIO(newline=''); writer=csv.writer(buf); writer.writerow(cols)
    for row in rows: writer.writerow([row[k] for k in cols])
    from fastapi.responses import Response
    return Response(content='\ufeff'+buf.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=TNMAA_Global_Recording_Provenance.csv'})

# --- Timbre Dataset Lab (v0.6.2): human-labelled research segments -----------
TIMBRE_FAMILIES = {'voice','strings_bowed','strings_plucked','winds_woodwind','winds_brass','percussion','keyboard','electronic','other','unknown'}

@app.post('/api/dataset/timbre-annotations')
async def create_timbre_annotation(file: UploadFile = File(...), start_s: float = Form(...), end_s: float = Form(...),
                                  instrument_family: str = Form(...), instrument_label: str = Form(''),
                                  annotator: str = Form(''), annotation_source: str = Form('human-listening'), notes: str = Form(''),
                                  recording_title: str = Form(''), artist_or_performer: str = Form(''), country: str = Form(''), region: str = Form(''),
                                  tradition: str = Form(''), genre: str = Form(''), subgenre: str = Form(''), recording_year: str = Form(''),
                                  source_reference: str = Form(''), rights_status: str = Form('unknown'), license_name: str = Form(''), metadata_notes: str = Form(''), request:Request=None):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 if instrument_family not in TIMBRE_FAMILIES: raise HTTPException(400,'Unknown instrument family label')
 if not (0 <= start_s < end_s) or end_s-start_s < .5: raise HTTPException(400,'Select a valid segment of at least 0.5 seconds')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  digest=_sha256_file(Path(temp))
  features=await _run_music_analysis(extract_timbre_segment_features,temp,start_s,end_s)
  owner=_request_owner(request)
  with conn() as c:
   if owner:
    cur=c.execute('INSERT INTO timbre_dataset_annotations(created_at,file_name,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source,notes,feature_json,owner_user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
     (_utc_now(),file.filename or 'audio',digest,float(start_s),float(end_s),instrument_family,instrument_label.strip(),annotator.strip(),annotation_source.strip() or 'human-listening',notes.strip(),json.dumps(features,ensure_ascii=False),owner))
   else:
    cur=c.execute('INSERT INTO timbre_dataset_annotations(created_at,file_name,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source,notes,feature_json) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
     (_utc_now(),file.filename or 'audio',digest,float(start_s),float(end_s),instrument_family,instrument_label.strip(),annotator.strip(),annotation_source.strip() or 'human-listening',notes.strip(),json.dumps(features,ensure_ascii=False)))
   annotation_id=cur.lastrowid
   metadata=locals(); metadata['owner_user_id']=owner
   _save_recording_metadata(c,digest,'training',metadata)
  return {'annotation_id':annotation_id,'file_name':file.filename or 'audio','file_sha256':digest,'start_s':start_s,'end_s':end_s,'instrument_family':instrument_family,'instrument_label':instrument_label,'features':features,
          'notice':'Features are stored with your human-supplied label. TNMAA does not infer or verify instrument identity.'}
 except HTTPException: raise
 except ValueError as exc: raise HTTPException(422,str(exc))
 except Exception as exc: raise HTTPException(422,detail=f'Timbre feature extraction failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.get('/api/dataset/timbre-annotations')
def list_timbre_annotations(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=c.execute('''SELECT a.id,a.created_at,a.file_name,a.file_sha256,a.start_s,a.end_s,a.instrument_family,a.instrument_label,a.annotator,a.annotation_source,a.notes,
                    COALESCE(r.status,'pending') AS review_status,COALESCE(r.reviewer,'') AS reviewer,COALESCE(r.review_note,'') AS review_note
                    FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE a.owner_user_id=? ORDER BY a.id DESC''',(owner,owner)).fetchall()
  else:
   rows=c.execute('''SELECT a.id,a.created_at,a.file_name,a.file_sha256,a.start_s,a.end_s,a.instrument_family,a.instrument_label,a.annotator,a.annotation_source,a.notes,
                    COALESCE(r.status,'pending') AS review_status,COALESCE(r.reviewer,'') AS reviewer,COALESCE(r.review_note,'') AS review_note
                    FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id ORDER BY a.id DESC''').fetchall()
 return [dict(r) for r in rows]

@app.get('/api/dataset/annotation-quality')
def timbre_annotation_quality(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=[dict(r) for r in c.execute('SELECT id,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source FROM timbre_dataset_annotations WHERE owner_user_id=? ORDER BY id',(owner,)).fetchall()]
   reviews=[dict(r) for r in c.execute('SELECT annotation_id,status,reviewer,review_note FROM timbre_annotation_reviews WHERE owner_user_id=?',(owner,)).fetchall()]
  else:
   rows=[dict(r) for r in c.execute('SELECT id,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source FROM timbre_dataset_annotations ORDER BY id').fetchall()]
   reviews=[dict(r) for r in c.execute('SELECT annotation_id,status,reviewer,review_note FROM timbre_annotation_reviews').fetchall()]
 return annotation_quality_report(rows,reviews)

@app.get('/api/dataset/annotator-agreement')
def get_annotator_agreement(partition: str = 'training', label_field: str = 'instrument_family', request: Request = None):
 if partition not in ('training','external_test'):
  raise HTTPException(400,'partition must be training or external_test')
 if label_field not in ('instrument_family','instrument_label'):
  raise HTTPException(400,'label_field must be instrument_family or instrument_label')
 table='timbre_dataset_annotations' if partition=='training' else 'external_test_annotations'
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try: require_owner_column(c,table)
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   rows=[dict(r) for r in c.execute(f'SELECT file_sha256,start_s,end_s,instrument_family,instrument_label,annotator FROM {table} WHERE owner_user_id=? ORDER BY id',(owner,)).fetchall()]
  else:
   rows=[dict(r) for r in c.execute(f'SELECT file_sha256,start_s,end_s,instrument_family,instrument_label,annotator FROM {table} ORDER BY id').fetchall()]
 result=pairwise_annotator_agreement(rows,label_field=label_field)
 result['dataset_partition']=partition
 return result

@app.patch('/api/dataset/timbre-annotations/{annotation_id}/review')
def review_timbre_annotation(annotation_id: int, status: str = Form(...), reviewer: str = Form(...), review_note: str = Form(''), request: Request = None):
 status=status.strip().lower(); reviewer=reviewer.strip()
 if status not in VALID_REVIEW_STATUSES: raise HTTPException(400,'Review status must be pending, accepted or rejected')
 if status != 'pending' and not reviewer: raise HTTPException(400,'Reviewer name is required for accepted or rejected decisions')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owned_record, OwnershipSchemaUnavailable, OwnedResourceNotFound
   try:
    require_owned_record(c,'timbre_dataset_annotations',annotation_id,owner)
   except OwnershipSchemaUnavailable as exc:
    raise HTTPException(503,'Account ownership schema is not ready.') from exc
   except OwnedResourceNotFound:
    raise HTTPException(404,'Annotation not found')
  else:
   exists=c.execute('SELECT id FROM timbre_dataset_annotations WHERE id=?',(annotation_id,)).fetchone()
   if not exists: raise HTTPException(404,'Annotation not found')
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try: require_owner_column(c,'timbre_annotation_reviews')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   c.execute('''INSERT INTO timbre_annotation_reviews(annotation_id,status,reviewer,review_note,reviewed_at,owner_user_id) VALUES(?,?,?,?,?,?)
                ON CONFLICT(annotation_id) DO UPDATE SET status=excluded.status,reviewer=excluded.reviewer,review_note=excluded.review_note,reviewed_at=excluded.reviewed_at
                WHERE timbre_annotation_reviews.owner_user_id=excluded.owner_user_id''',
             (annotation_id,status,reviewer,review_note.strip(),_utc_now(),owner))
   if c.execute('SELECT changes()').fetchone()[0] == 0: raise HTTPException(409,'Review record is owned by another account.')
  else:
   c.execute('''INSERT INTO timbre_annotation_reviews(annotation_id,status,reviewer,review_note,reviewed_at) VALUES(?,?,?,?,?)
                ON CONFLICT(annotation_id) DO UPDATE SET status=excluded.status,reviewer=excluded.reviewer,review_note=excluded.review_note,reviewed_at=excluded.reviewed_at''',
             (annotation_id,status,reviewer,review_note.strip(),_utc_now()))
 return {'annotation_id':annotation_id,'status':status,'reviewer':reviewer,'review_note':review_note.strip()}

@app.post('/api/dataset/multi-instrument-labels')
def create_multi_instrument_label(annotation_id: int = Form(...), instrument_label: str = Form(...), confidence: float = Form(1.0), annotator: str = Form(''), evidence_note: str = Form(''),request:Request=None):
 label=instrument_label.strip()
 if not label or len(label)>120: raise HTTPException(422,'instrument_label must contain 1–120 characters')
 if not 0 <= confidence <= 1: raise HTTPException(422,'confidence must be between 0 and 1')
 owner=_request_owner(request)
 with conn() as c:
  if owner: parent=c.execute('SELECT id FROM timbre_dataset_annotations WHERE id=? AND owner_user_id=?',(annotation_id,owner)).fetchone()
  else: parent=c.execute('SELECT id FROM timbre_dataset_annotations WHERE id=?',(annotation_id,)).fetchone()
  if not parent: raise HTTPException(404,'Training segment annotation not found')
  try:
   if owner: cur=c.execute('INSERT INTO multi_instrument_presence_labels(annotation_id,instrument_label,confidence,annotator,evidence_note,created_at,owner_user_id) VALUES(?,?,?,?,?,?,?)',(annotation_id,label,float(confidence),annotator.strip(),evidence_note.strip(),_utc_now(),owner))
   else: cur=c.execute('INSERT INTO multi_instrument_presence_labels(annotation_id,instrument_label,confidence,annotator,evidence_note,created_at) VALUES(?,?,?,?,?,?)',(annotation_id,label,float(confidence),annotator.strip(),evidence_note.strip(),_utc_now()))
  except sqlite3.IntegrityError:
   raise HTTPException(409,'This instrument label already exists for the selected segment')
 return {'label_id':cur.lastrowid,'annotation_id':annotation_id,'instrument_label':label,'confidence':confidence,'review_status':'pending','notice':'Human-supplied instrument presence label. It is excluded from model evaluation until accepted by a reviewer.'}

@app.get('/api/dataset/multi-instrument-labels')
def list_multi_instrument_labels(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=c.execute('''SELECT l.*,a.file_name,a.file_sha256,a.start_s,a.end_s,COALESCE(r.status,'pending') AS segment_review_status
                    FROM multi_instrument_presence_labels l JOIN timbre_dataset_annotations a ON a.id=l.annotation_id AND a.owner_user_id=?
                    LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE l.owner_user_id=? ORDER BY l.id DESC''',(owner,owner,owner)).fetchall()
  else:
   rows=c.execute('''SELECT l.*,a.file_name,a.file_sha256,a.start_s,a.end_s,COALESCE(r.status,'pending') AS segment_review_status
                    FROM multi_instrument_presence_labels l JOIN timbre_dataset_annotations a ON a.id=l.annotation_id
                    LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id ORDER BY l.id DESC''').fetchall()
 return [dict(r) for r in rows]

@app.patch('/api/dataset/multi-instrument-labels/{label_id}/review')
def review_multi_instrument_label(label_id: int, status: str = Form(...), reviewer: str = Form(...), review_note: str = Form(''),request:Request=None):
 status=status.strip().lower(); reviewer=reviewer.strip()
 if status not in VALID_REVIEW_STATUSES: raise HTTPException(400,'Review status must be pending, accepted or rejected')
 if status != 'pending' and not reviewer: raise HTTPException(400,'Reviewer name is required for accepted or rejected decisions')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   exists=c.execute('SELECT id FROM multi_instrument_presence_labels WHERE id=? AND owner_user_id=?',(label_id,owner)).fetchone()
   if not exists: raise HTTPException(404,'Multi-instrument label not found')
   c.execute('UPDATE multi_instrument_presence_labels SET review_status=?,reviewer=?,review_note=?,reviewed_at=? WHERE id=? AND owner_user_id=?',(status,reviewer,review_note.strip(),_utc_now(),label_id,owner))
  else:
   exists=c.execute('SELECT id FROM multi_instrument_presence_labels WHERE id=?',(label_id,)).fetchone()
   if not exists: raise HTTPException(404,'Multi-instrument label not found')
   c.execute('UPDATE multi_instrument_presence_labels SET review_status=?,reviewer=?,review_note=?,reviewed_at=? WHERE id=?',(status,reviewer,review_note.strip(),_utc_now(),label_id))
 return {'label_id':label_id,'review_status':status,'reviewer':reviewer,'review_note':review_note.strip()}

def _dataset_owner_ready(c,owner):
 if not owner: return
 from .ownership import require_owner_column, OwnershipSchemaUnavailable
 try:
  for table in ('timbre_dataset_annotations','timbre_annotation_reviews','multi_instrument_presence_labels'):
   require_owner_column(c,table)
 except OwnershipSchemaUnavailable as exc:
  raise HTTPException(503,'Account ownership schema is not ready.') from exc

def _accepted_multilabel_rows(c,owner=None):
 _dataset_owner_ready(c,owner)
 if owner:
  rows=c.execute("""SELECT a.id AS annotation_id,a.file_sha256,a.feature_json,l.instrument_label AS labels_json
       FROM timbre_dataset_annotations a
       JOIN timbre_annotation_reviews ar ON ar.annotation_id=a.id AND ar.status='accepted' AND ar.owner_user_id=?
       JOIN multi_instrument_presence_labels l ON l.annotation_id=a.id AND l.review_status='accepted' AND l.owner_user_id=?
       WHERE a.owner_user_id=? ORDER BY a.id""",(owner,owner,owner)).fetchall()
 else:
  rows=c.execute("""SELECT a.id AS annotation_id,a.file_sha256,a.feature_json,l.instrument_label AS labels_json
       FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews ar ON ar.annotation_id=a.id AND ar.status='accepted'
       JOIN multi_instrument_presence_labels l ON l.annotation_id=a.id AND l.review_status='accepted' ORDER BY a.id""").fetchall()
 grouped={}
 for row in rows:
  key=row['annotation_id']
  if key not in grouped: grouped[key]={'annotation_id':key,'file_sha256':row['file_sha256'],'feature_json':row['feature_json'],'labels':[]}
  grouped[key]['labels'].append(row['labels_json'])
 return list(grouped.values())

@app.get('/api/dataset/multi-instrument-readiness')
def multi_instrument_dataset_readiness(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  _dataset_owner_ready(c,owner)
  rows=_accepted_multilabel_rows(c,owner)
  if owner:
   pending=c.execute("SELECT COUNT(*) n FROM multi_instrument_presence_labels WHERE review_status='pending' AND owner_user_id=?",(owner,)).fetchone()['n']
   rejected=c.execute("SELECT COUNT(*) n FROM multi_instrument_presence_labels WHERE review_status='rejected' AND owner_user_id=?",(owner,)).fetchone()['n']
  else:
   pending=c.execute("SELECT COUNT(*) n FROM multi_instrument_presence_labels WHERE review_status='pending'").fetchone()['n']
   rejected=c.execute("SELECT COUNT(*) n FROM multi_instrument_presence_labels WHERE review_status='rejected'").fetchone()['n']
 result=multilabel_readiness(rows)
 result['label_review_counts']={'pending':int(pending),'rejected':int(rejected),'accepted':sum(len(x['labels']) for x in rows)}
 return result

@app.post('/api/dataset/multi-instrument-baseline-evaluation')
def multi_instrument_baseline_evaluation(request:Request=None):
 owner=_request_owner(request)
 with conn() as c: rows=_accepted_multilabel_rows(c,owner)
 try: return evaluate_multilabel_baseline(rows)
 except ValueError as exc: raise HTTPException(409,detail=str(exc))

@app.get('/api/dataset/instrument-readiness')
def instrument_dataset_readiness(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   _dataset_owner_ready(c,owner)
   rows=[dict(r) for r in c.execute('SELECT file_sha256,instrument_family,feature_json FROM timbre_dataset_annotations WHERE owner_user_id=? ORDER BY id',(owner,)).fetchall()]
  else: rows=[dict(r) for r in c.execute('SELECT file_sha256,instrument_family,feature_json FROM timbre_dataset_annotations ORDER BY id').fetchall()]
 return dataset_readiness(rows)

@app.post('/api/dataset/instrument-baseline-evaluation')
def instrument_baseline_evaluation(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   _dataset_owner_ready(c,owner)
   rows=[dict(r) for r in c.execute('SELECT file_sha256,instrument_family,feature_json FROM timbre_dataset_annotations WHERE owner_user_id=? ORDER BY id',(owner,)).fetchall()]
  else: rows=[dict(r) for r in c.execute('SELECT file_sha256,instrument_family,feature_json FROM timbre_dataset_annotations ORDER BY id').fetchall()]
 try: return evaluate_nearest_centroid(rows)
 except ValueError as exc: raise HTTPException(409,detail=str(exc))

@app.post('/api/dataset/instrument-model-comparison')
def instrument_model_comparison(repeats: int = 10,request:Request=None):
 if repeats < 3 or repeats > 30: raise HTTPException(422, detail='repeats must be between 3 and 30')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   _dataset_owner_ready(c,owner)
   rows=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE r.status='accepted' AND a.owner_user_id=? ORDER BY a.id",(owner,owner)).fetchall()]
   review_counts={row['status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS status,COUNT(*) AS n FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE a.owner_user_id=? GROUP BY COALESCE(r.status,'pending')",(owner,owner)).fetchall()}
  else:
   rows=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' ORDER BY a.id").fetchall()]
   review_counts={row['status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS status,COUNT(*) AS n FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id GROUP BY COALESCE(r.status,'pending')").fetchall()}
 try:
  result=evaluate_model_comparison(rows,repeats=repeats)
  result['annotation_policy']={'included':'accepted annotations only','review_status_counts':{k:int(review_counts.get(k,0)) for k in ('accepted','pending','rejected')},'excluded_pending':int(review_counts.get('pending',0)),'excluded_rejected':int(review_counts.get('rejected',0))}
  return result
 except ValueError as exc: raise HTTPException(409,detail=str(exc))

@app.post('/api/dataset/instrument-repeated-evaluation')
def instrument_repeated_evaluation(repeats: int = 10,request:Request=None):
 if repeats < 3 or repeats > 30: raise HTTPException(422, detail='repeats must be between 3 and 30')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   _dataset_owner_ready(c,owner)
   rows=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE r.status='accepted' AND a.owner_user_id=? ORDER BY a.id",(owner,owner)).fetchall()]
   review_counts={row['status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS status,COUNT(*) AS n FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE a.owner_user_id=? GROUP BY COALESCE(r.status,'pending')",(owner,owner)).fetchall()}
  else:
   rows=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' ORDER BY a.id").fetchall()]
   review_counts={row['status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS status,COUNT(*) AS n FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id GROUP BY COALESCE(r.status,'pending')").fetchall()}
 try:
  result=evaluate_repeated_grouped_holdout(rows,repeats=repeats)
  result['annotation_policy']={'included':'accepted annotations only','review_status_counts':{k:int(review_counts.get(k,0)) for k in ('accepted','pending','rejected')},'excluded_pending':int(review_counts.get('pending',0)),'excluded_rejected':int(review_counts.get('rejected',0))}
  return result
 except ValueError as exc: raise HTTPException(409,detail=str(exc))


@app.post('/api/dataset/external-test-annotations')
async def create_external_test_annotation(file: UploadFile = File(...), start_s: float = Form(...), end_s: float = Form(...),
                                          instrument_family: str = Form(...), instrument_label: str = Form(''),
                                          annotator: str = Form(''), annotation_source: str = Form('human-listening'),
                                          notes: str = Form(''), recording_title: str = Form(''), artist_or_performer: str = Form(''), country: str = Form(''), region: str = Form(''),
                                          tradition: str = Form(''), genre: str = Form(''), subgenre: str = Form(''), recording_year: str = Form(''),
                                          source_reference: str = Form(''), rights_status: str = Form('unknown'), license_name: str = Form(''), metadata_notes: str = Form(''), request: Request = None):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED: raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 if instrument_family not in TIMBRE_FAMILIES: raise HTTPException(400,'Unknown instrument family label')
 if not (0 <= start_s < end_s) or end_s-start_s < .5: raise HTTPException(400,'Select a valid segment of at least 0.5 seconds')
 temp=None
 try:
  temp=await _limited_temp_upload(file,suffix)
  digest=_sha256_file(Path(temp))
  owner=_request_owner(request)
  with conn() as c:
   if owner:
    from .ownership import require_owner_column, OwnershipSchemaUnavailable
    try: require_owner_column(c,'timbre_dataset_annotations')
    except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
    training_match=c.execute('SELECT 1 FROM timbre_dataset_annotations WHERE file_sha256=? AND owner_user_id=? LIMIT 1',(digest,owner)).fetchone()
   else:
    training_match=c.execute('SELECT 1 FROM timbre_dataset_annotations WHERE file_sha256=? LIMIT 1',(digest,)).fetchone()
  if training_match:
   raise HTTPException(409,'This exact source file exists in the training dataset. External test recordings must be independent.')
  features=await _run_music_analysis(extract_timbre_segment_features,temp,start_s,end_s)
  with conn() as c:
   if owner:
    from .ownership import require_owner_column, OwnershipSchemaUnavailable
    try: require_owner_column(c,'external_test_annotations')
    except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
    cur=c.execute('INSERT INTO external_test_annotations(created_at,file_name,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source,notes,feature_json,owner_user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
     (_utc_now(),file.filename or 'audio',digest,float(start_s),float(end_s),instrument_family,instrument_label.strip(),annotator.strip(),annotation_source.strip() or 'human-listening',notes.strip(),json.dumps(features,ensure_ascii=False),owner))
   else:
    cur=c.execute('INSERT INTO external_test_annotations(created_at,file_name,file_sha256,start_s,end_s,instrument_family,instrument_label,annotator,annotation_source,notes,feature_json) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
     (_utc_now(),file.filename or 'audio',digest,float(start_s),float(end_s),instrument_family,instrument_label.strip(),annotator.strip(),annotation_source.strip() or 'human-listening',notes.strip(),json.dumps(features,ensure_ascii=False)))
   annotation_id=cur.lastrowid
   _save_recording_metadata(c,digest,'external_test',locals())
  return {'annotation_id':annotation_id,'file_name':file.filename or 'audio','file_sha256':digest,
          'instrument_family':instrument_family,'review_status':'pending',
          'notice':'Stored in the separate external-test collection. The human-supplied label requires review; external records are never used for model fitting.'}
 except HTTPException: raise
 except ValueError as exc: raise HTTPException(422,str(exc))
 except Exception as exc: raise HTTPException(422,detail=f'External feature extraction failed: {exc}')
 finally:
  if temp and os.path.exists(temp): os.unlink(temp)

@app.get('/api/dataset/external-test-annotations')
def list_external_test_annotations(request: Request):
 owner=_request_owner(request)
 with conn() as c:
  query='''SELECT a.id,a.created_at,a.file_name,a.file_sha256,a.start_s,a.end_s,a.instrument_family,a.instrument_label,a.annotator,a.annotation_source,a.notes,
           COALESCE(r.status,'pending') AS review_status,COALESCE(r.reviewer,'') AS reviewer,COALESCE(r.review_note,'') AS review_note
           FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id'''
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try: require_owner_column(c,'external_test_annotations')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   rows=c.execute(query+' WHERE a.owner_user_id=? ORDER BY a.id DESC',(owner,)).fetchall()
  else:
   rows=c.execute(query+' ORDER BY a.id DESC').fetchall()
 return [dict(r) for r in rows]

@app.patch('/api/dataset/external-test-annotations/{annotation_id}/review')
def review_external_test_annotation(annotation_id: int, status: str = Form(...), reviewer: str = Form(...), review_note: str = Form(''), request: Request = None):
 status=status.strip().lower(); reviewer=reviewer.strip()
 if status not in VALID_REVIEW_STATUSES: raise HTTPException(400,'Review status must be pending, accepted or rejected')
 if status != 'pending' and not reviewer: raise HTTPException(400,'Reviewer name is required for accepted or rejected decisions')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owned_record, OwnershipSchemaUnavailable, OwnedResourceNotFound
   try: require_owned_record(c,'external_test_annotations',annotation_id,owner)
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   except OwnedResourceNotFound: raise HTTPException(404,'External annotation not found')
  else:
   exists=c.execute('SELECT id FROM external_test_annotations WHERE id=?',(annotation_id,)).fetchone()
   if not exists: raise HTTPException(404,'External annotation not found')
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try: require_owner_column(c,'external_test_reviews')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   c.execute('INSERT INTO external_test_reviews(annotation_id,status,reviewer,review_note,reviewed_at,owner_user_id) VALUES(?,?,?,?,?,?) ON CONFLICT(annotation_id) DO UPDATE SET status=excluded.status,reviewer=excluded.reviewer,review_note=excluded.review_note,reviewed_at=excluded.reviewed_at WHERE external_test_reviews.owner_user_id=excluded.owner_user_id',
             (annotation_id,status,reviewer,review_note.strip(),_utc_now(),owner))
   if c.execute('SELECT changes()').fetchone()[0] == 0: raise HTTPException(409,'Review record is owned by another account.')
  else:
   c.execute('INSERT INTO external_test_reviews(annotation_id,status,reviewer,review_note,reviewed_at) VALUES(?,?,?,?,?) ON CONFLICT(annotation_id) DO UPDATE SET status=excluded.status,reviewer=excluded.reviewer,review_note=excluded.review_note,reviewed_at=excluded.reviewed_at',
             (annotation_id,status,reviewer,review_note.strip(),_utc_now()))
 return {'annotation_id':annotation_id,'status':status,'reviewer':reviewer,'review_note':review_note.strip()}

@app.get('/api/dataset/external-test-readiness')
def external_test_readiness(request: Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try:
    require_owner_column(c,'timbre_dataset_annotations'); require_owner_column(c,'external_test_annotations')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   training=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' AND a.owner_user_id=?",(owner,)).fetchall()]
   external=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,COALESCE(r.status,'pending') AS review_status FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id WHERE a.owner_user_id=?",(owner,)).fetchall()]
   counts={row['review_status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS review_status,COUNT(*) AS n FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id WHERE a.owner_user_id=? GROUP BY COALESCE(r.status,'pending')",(owner,)).fetchall()}
  else:
   training=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id WHERE r.status='accepted'").fetchall()]
   external=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,COALESCE(r.status,'pending') AS review_status FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id").fetchall()]
   counts={row['review_status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS review_status,COUNT(*) AS n FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id GROUP BY COALESCE(r.status,'pending')").fetchall()}
 train_hashes={r['file_sha256'] for r in training}
 accepted=[r for r in external if r['review_status']=='accepted']
 accepted_hashes={r['file_sha256'] for r in accepted}
 overlap=sorted(train_hashes & accepted_hashes)
 train_classes=sorted({r['instrument_family'] for r in training})
 ext_counts={label:len({r['file_sha256'] for r in accepted if r['instrument_family']==label}) for label in train_classes}
 missing=[label for label in train_classes if ext_counts.get(label,0)==0]
 return {'training_classes':train_classes,'accepted_external_annotations':len(accepted),'external_source_recordings':len(accepted_hashes),'external_recordings_by_training_class':ext_counts,'review_status_counts':{k:int(counts.get(k,0)) for k in ('accepted','pending','rejected')},'source_hash_overlap_count':len(overlap),'source_hash_overlap':overlap,'missing_external_classes':missing,'status':'ready_for_external_evaluation' if len(train_classes)>0 and not missing and not overlap else 'not_ready'}

@app.post('/api/dataset/external-test-evaluation')
def external_test_evaluation(request: Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try:
    require_owner_column(c,'timbre_dataset_annotations')
    require_owner_column(c,'external_test_annotations')
    require_owner_column(c,'external_test_runs')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   training=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' AND a.owner_user_id=? ORDER BY a.id",(owner,)).fetchall()]
   external=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM external_test_annotations a JOIN external_test_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' AND a.owner_user_id=? ORDER BY a.id",(owner,)).fetchall()]
   counts={row['status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS status,COUNT(*) AS n FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id WHERE a.owner_user_id=? GROUP BY COALESCE(r.status,'pending')",(owner,)).fetchall()}
  else:
   training=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM timbre_dataset_annotations a JOIN timbre_annotation_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' ORDER BY a.id").fetchall()]
   external=[dict(r) for r in c.execute("SELECT a.file_sha256,a.instrument_family,a.feature_json FROM external_test_annotations a JOIN external_test_reviews r ON r.annotation_id=a.id WHERE r.status='accepted' ORDER BY a.id").fetchall()]
   counts={row['status']:row['n'] for row in c.execute("SELECT COALESCE(r.status,'pending') AS status,COUNT(*) AS n FROM external_test_annotations a LEFT JOIN external_test_reviews r ON r.annotation_id=a.id GROUP BY COALESCE(r.status,'pending')").fetchall()}
 try:
  result=evaluate_external_dataset(training,external)
  result['annotation_policy']={'training':'accepted training annotations only','external_test':'accepted external annotations only; separate table and fixed holdout','external_review_status_counts':{k:int(counts.get(k,0)) for k in ('accepted','pending','rejected')}}
  run_time=_utc_now()
  training_hashes=sorted({row['file_sha256'] for row in training})
  external_hashes=sorted({row['file_sha256'] for row in external})
  with conn() as c:
   if owner:
    prior_runs=c.execute('SELECT COUNT(*) AS n FROM external_test_runs WHERE owner_user_id=?',(owner,)).fetchone()['n']
    cur=c.execute('INSERT INTO external_test_runs(created_at,training_source_hashes_json,external_source_hashes_json,result_json,owner_user_id) VALUES(?,?,?,?,?)',
     (run_time,json.dumps(training_hashes),json.dumps(external_hashes),json.dumps(result,ensure_ascii=False),owner))
   else:
    prior_runs=c.execute('SELECT COUNT(*) AS n FROM external_test_runs').fetchone()['n']
    cur=c.execute('INSERT INTO external_test_runs(created_at,training_source_hashes_json,external_source_hashes_json,result_json) VALUES(?,?,?,?)',
     (run_time,json.dumps(training_hashes),json.dumps(external_hashes),json.dumps(result,ensure_ascii=False)))
   result['run_id']=cur.lastrowid
   result['run_created_at']=run_time
   result['prior_external_runs']=int(prior_runs)
   c.execute('UPDATE external_test_runs SET result_json=? WHERE id=?',(json.dumps(result,ensure_ascii=False),cur.lastrowid))
  return result
 except ValueError as exc:
  raise HTTPException(409,detail=str(exc))

@app.get('/api/dataset/external-test-runs')
def list_external_test_runs(request: Request):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try: require_owner_column(c,'external_test_runs')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   rows=c.execute('SELECT id,created_at,training_source_hashes_json,external_source_hashes_json,result_json FROM external_test_runs WHERE owner_user_id=? ORDER BY id DESC',(owner,)).fetchall()
  else:
   rows=c.execute('SELECT id,created_at,training_source_hashes_json,external_source_hashes_json,result_json FROM external_test_runs ORDER BY id DESC').fetchall()
 output=[]
 for row in rows:
  result=json.loads(row['result_json'])
  output.append({'run_id':row['id'],'created_at':row['created_at'],'training_source_recordings':len(json.loads(row['training_source_hashes_json'])),'external_source_recordings':len(json.loads(row['external_source_hashes_json'])),'model_metrics':{name:{'accuracy':model['accuracy'],'macro_f1':model['macro_f1']} for name,model in result.get('models',{}).items()}})
 return output

@app.get('/api/dataset/timbre-annotations.csv')
def export_timbre_annotations_csv(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   from .ownership import require_owner_column, OwnershipSchemaUnavailable
   try:
    require_owner_column(c,'timbre_dataset_annotations'); require_owner_column(c,'timbre_annotation_reviews')
   except OwnershipSchemaUnavailable as exc: raise HTTPException(503,'Account ownership schema is not ready.') from exc
   rows=c.execute('''SELECT a.*,COALESCE(r.status,'pending') AS review_status,COALESCE(r.reviewer,'') AS reviewer,COALESCE(r.review_note,'') AS review_note FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id AND r.owner_user_id=? WHERE a.owner_user_id=? ORDER BY a.id''',(owner,owner)).fetchall()
  else:
   rows=c.execute('''SELECT a.*,COALESCE(r.status,'pending') AS review_status,COALESCE(r.reviewer,'') AS reviewer,COALESCE(r.review_note,'') AS review_note FROM timbre_dataset_annotations a LEFT JOIN timbre_annotation_reviews r ON r.annotation_id=a.id ORDER BY a.id''').fetchall()
 if not rows: raise HTTPException(404,'No manually annotated timbre segments are available yet')
 buf=io.StringIO(newline=''); writer=csv.writer(buf)
 writer.writerow(['annotation_id','created_at_utc','file_name','file_sha256','start_s','end_s','instrument_family','instrument_label','annotator','annotation_source','notes','review_status','reviewer','review_note','feature_name','feature_value'])
 for row in rows:
  features=json.loads(row['feature_json'])
  base=[row['id'],row['created_at'],row['file_name'],row['file_sha256'],row['start_s'],row['end_s'],row['instrument_family'],row['instrument_label'],row['annotator'],row['annotation_source'],row['notes'],row['review_status'],row['reviewer'],row['review_note']]
  def flatten(obj,prefix=''):
   if isinstance(obj,dict):
    for k,v in obj.items(): yield from flatten(v,f'{prefix}.{k}' if prefix else k)
   elif isinstance(obj,list):
    for i,v in enumerate(obj): yield from flatten(v,f'{prefix}[{i}]')
   else: yield prefix,obj
  for key,value in flatten(features): writer.writerow(base+[key,value])
 from fastapi.responses import Response
 return Response(content='\ufeff'+buf.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=TNMAA_Timbre_Annotated_Dataset.csv'})


# V0.9.4 · Optional Demucs source separation. Separation is an estimated stem decomposition.
@app.get('/api/source-separation/status')
def source_separation_status():
 return {
  'demucs_available': demucs_available(),
  'supported_models': sorted(ALLOWED_MODELS),
  'model_weights_cached': {name: model_weights_cached(name) for name in sorted(ALLOWED_MODELS)},
  'expected_stems': ['vocals','drums','bass','other','guitar','piano'],
  'install_hint': 'Install backend/requirements-separation.txt and prepare the model checkpoint locally. TNMAA will not download model weights.',
  'method_note': 'Demucs stems are model estimates and may contain bleed, missing transients or artifacts. They are not isolated ground-truth instrument recordings. Model weights must already exist in the local Torch cache; no network download is performed by TNMAA.'
 }

@app.post('/api/source-separation/jobs')
async def create_source_separation_job(file: UploadFile = File(...), model_name: str = Form('htdemucs'), request:Request=None):
 suffix=Path(file.filename or '').suffix.lower()
 if suffix not in ALLOWED:
  raise HTTPException(400,'Supported formats: MP3, WAV, FLAC, OGG, M4A')
 try:
  model_name=validate_model(model_name)
 except ValueError as exc:
  raise HTTPException(400,str(exc))
 if not demucs_available():
  raise HTTPException(503,'Demucs is not installed. Install backend/requirements-separation.txt in the same Python environment, then restart TNMAA.')
 job_id=uuid.uuid4().hex[:16]
 job_root=DATA_DIR/'source_separation'/'jobs'/job_id
 job_root.mkdir(parents=True,exist_ok=True)
 source_path=job_root/('source'+suffix)
 try:
  size,digest=await _write_upload_limited(file,source_path)
  try:
   try:
    await asyncio.wait_for(SOURCE_SEPARATION_SEMAPHORE.acquire(),timeout=0.25)
   except asyncio.TimeoutError:
    raise HTTPException(503,'Source separation is busy. Please retry when the current job finishes.')
   try:
    result=await asyncio.to_thread(separate_audio,source_path,job_root/'separated',model_name,timeout_s=1800)
   finally:
    SOURCE_SEPARATION_SEMAPHORE.release()
   stem_records={}
   for name,path in result['stems'].items():
    rel=path.relative_to(DATA_DIR).as_posix()
    stem_records[name]={'relative_path':rel,'size_bytes':path.stat().st_size,
                        'sha256':_sha256_file(path)}
   log='\\n'.join(x for x in (result.get('stdout_tail'),result.get('stderr_tail')) if x)
   note='Estimated source separation. Review each stem for bleed and artifacts before treating it as an annotation source.'
   owner=_request_owner(request)
   with conn() as c:
    if owner:
     c.execute('INSERT INTO source_separation_jobs(id,created_at,source_file_name,source_sha256,model_name,status,output_dir,stems_json,log_text,separation_note,owner_user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
      (job_id,_utc_now(),file.filename or 'audio',digest,model_name,'completed',str(job_root/'separated'),json.dumps(stem_records),log,note,owner))
    else:
     c.execute('INSERT INTO source_separation_jobs(id,created_at,source_file_name,source_sha256,model_name,status,output_dir,stems_json,log_text,separation_note) VALUES(?,?,?,?,?,?,?,?,?,?)',
      (job_id,_utc_now(),file.filename or 'audio',digest,model_name,'completed',str(job_root/'separated'),json.dumps(stem_records),log,note))
   return {'job_id':job_id,'status':'completed','source_file_name':file.filename or 'audio',
           'source_sha256':digest,'model_name':model_name,'stems':{
             name:{**meta,'download_url':f'/api/source-separation/jobs/{job_id}/stems/{name}'}
             for name,meta in stem_records.items()},'separation_note':note}
  except HTTPException:
   raise
  except Exception as exc:
   owner=_request_owner(request)
   with conn() as c:
    if owner:
     c.execute('INSERT INTO source_separation_jobs(id,created_at,source_file_name,source_sha256,model_name,status,output_dir,stems_json,log_text,separation_note,owner_user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
      (job_id,_utc_now(),file.filename or 'audio',digest,model_name,'failed',str(job_root/'separated'),'{}',str(exc)[-3000:],'No stems were created.',owner))
    else:
     c.execute('INSERT INTO source_separation_jobs(id,created_at,source_file_name,source_sha256,model_name,status,output_dir,stems_json,log_text,separation_note) VALUES(?,?,?,?,?,?,?,?,?,?)',
      (job_id,_utc_now(),file.filename or 'audio',digest,model_name,'failed',str(job_root/'separated'),'{}',str(exc)[-3000:],'No stems were created.'))
   raise HTTPException(422,detail=f'Source separation failed: {exc}')
 except HTTPException:
  shutil.rmtree(job_root,ignore_errors=True)
  raise
 except Exception as exc:
  shutil.rmtree(job_root,ignore_errors=True)
  raise HTTPException(422,detail=f'Could not store source audio: {exc}')

@app.get('/api/source-separation/jobs')
def list_source_separation_jobs(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner: rows=c.execute('SELECT id,created_at,source_file_name,source_sha256,model_name,status,stems_json,separation_note FROM source_separation_jobs WHERE owner_user_id=? ORDER BY created_at DESC',(owner,)).fetchall()
  else: rows=c.execute('SELECT id,created_at,source_file_name,source_sha256,model_name,status,stems_json,separation_note FROM source_separation_jobs ORDER BY created_at DESC').fetchall()
 return [{'job_id':r['id'],'created_at':r['created_at'],'source_file_name':r['source_file_name'],
          'source_sha256':r['source_sha256'],'model_name':r['model_name'],'status':r['status'],
          'stems':{name:{**meta,'download_url':f"/api/source-separation/jobs/{r['id']}/stems/{name}"} for name,meta in json.loads(r['stems_json']).items()},
          'separation_note':r['separation_note']} for r in rows]

@app.get('/api/source-separation/jobs/{job_id}/stems/{stem_name}')
def download_source_separation_stem(job_id: str, stem_name: str, request:Request=None):
 from fastapi.responses import FileResponse
 if stem_name not in {'vocals','drums','bass','other','guitar','piano'}:
  raise HTTPException(404,'Unknown stem name')
 owner=_request_owner(request)
 with conn() as c:
  if owner: row=c.execute('SELECT source_file_name,stems_json FROM source_separation_jobs WHERE id=? AND status=? AND owner_user_id=?',(job_id,'completed',owner)).fetchone()
  else: row=c.execute('SELECT source_file_name,stems_json FROM source_separation_jobs WHERE id=? AND status=?',(job_id,'completed')).fetchone()
 if not row: raise HTTPException(404,'Completed separation job not found')
 meta=json.loads(row['stems_json']).get(stem_name)
 if not meta: raise HTTPException(404,'This stem is not available for the selected model.')
 path=(DATA_DIR/meta['relative_path']).resolve()
 base=(DATA_DIR/'source_separation'/'jobs'/job_id).resolve()
 if base not in path.parents or not path.is_file():
  raise HTTPException(404,'Stem file is missing.')
 return FileResponse(path,media_type='audio/wav',filename=f"{Path(row['source_file_name']).stem}_{stem_name}.wav")



# V0.9.5 · stem-aware measurements and stem-specific exploratory descriptors.
@app.post('/api/source-separation/jobs/{job_id}/analyze')
def analyze_separated_stems(job_id: str,request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner: job=c.execute("SELECT id,source_file_name,model_name,status,stems_json FROM source_separation_jobs WHERE id=? AND owner_user_id=?",(job_id,owner)).fetchone()
  else: job=c.execute("SELECT id,source_file_name,model_name,status,stems_json FROM source_separation_jobs WHERE id=?",(job_id,)).fetchone()
 if not job: raise HTTPException(404,'Source-separation job not found')
 if job['status']!='completed': raise HTTPException(409,'Only completed separation jobs can be analyzed')
 stem_meta=json.loads(job['stems_json'])
 if not stem_meta: raise HTTPException(409,'No stems are available for this job')
 results=[]
 for stem_name,meta in sorted(stem_meta.items()):
  if stem_name not in {'vocals','drums','bass','other','guitar','piano'}: continue
  path=(DATA_DIR/meta['relative_path']).resolve()
  base=(DATA_DIR/'source_separation'/'jobs'/job_id).resolve()
  if base not in path.parents or not path.is_file():
   raise HTTPException(404,f'Stem file missing or outside the job directory: {stem_name}')
  digest=_sha256_file(path)
  if digest != meta.get('sha256'):
   raise HTTPException(409,f'Stem integrity check failed for {stem_name}')
  try:
   measured=analyze_audio(str(path),f"{Path(job['source_file_name']).stem}_{stem_name}.wav")
   specialized={}
   if stem_name=='vocals':
    try:
     specialized['vocal_melody']=analyze_vocal_stem(str(path))
    except Exception as exc:
     specialized['vocal_melody_note']=f'Vocal pitch analysis unavailable: {exc}'
   elif stem_name=='drums':
    try:
     specialized['rhythm_pattern']=analyze_rhythm_pattern(str(path))
    except Exception as exc:
     specialized['rhythm_pattern_note']=f'Rhythm analysis unavailable: {exc}'
   elif stem_name in {'bass','other','guitar','piano'}:
    try:
     duration=float(measured.get('duration_seconds',0))
     specialized['timbre_features']=extract_timbre_segment_features(str(path),0.0,duration)
    except Exception as exc:
     specialized['timbre_features_note']=f'Timbre feature extraction unavailable: {exc}'
   specialized_summary={}
   if 'vocal_melody' in specialized:
    vm=specialized['vocal_melody']
    specialized_summary={'median_f0_hz':vm.get('median_f0_hz'),'voiced_frame_percent':vm.get('voiced_frame_percent'),'note_event_count':len(vm.get('note_events',[]))}
   if 'rhythm_pattern' in specialized:
    rp=specialized['rhythm_pattern']
    specialized_summary={'onset_count':rp.get('onset_count'),'offbeat_onset_ratio':rp.get('offbeat_onset_ratio'),'beat_interval_cv':rp.get('beat_interval_cv')}
   if 'timbre_features' in specialized:
    tf=specialized['timbre_features']
    specialized_summary={'spectral_centroid_hz_mean':tf.get('spectral_centroid_hz',{}).get('mean'),
                         'spectral_flatness_mean':tf.get('spectral_flatness',{}).get('mean'),
                         'harmonic_energy_ratio':tf.get('hpss_harmonic_energy_ratio'),
                         'percussive_energy_ratio':tf.get('hpss_percussive_energy_ratio')}
   result={
    'job_id':job_id,'source_file_name':job['source_file_name'],'model_name':job['model_name'],
    'stem_name':stem_name,'stem_sha256':digest,'analysis':measured,'specialized':specialized,
    'specialized_summary':specialized_summary,
    'interpretation_note':'Measurements describe a model-separated estimated stem, not a verified isolated source. Stem bleed and separation artifacts can affect all measurements.'
   }
   with conn() as c:
    if owner:
     c.execute('INSERT INTO source_stem_analyses(job_id,stem_name,stem_sha256,analyzed_at,result_json,owner_user_id) VALUES(?,?,?,?,?,?) ON CONFLICT(job_id,stem_name) DO UPDATE SET stem_sha256=excluded.stem_sha256,analyzed_at=excluded.analyzed_at,result_json=excluded.result_json,owner_user_id=excluded.owner_user_id',
      (job_id,stem_name,digest,_utc_now(),json.dumps(result,ensure_ascii=False),owner))
    else:
     c.execute('INSERT INTO source_stem_analyses(job_id,stem_name,stem_sha256,analyzed_at,result_json) VALUES(?,?,?,?,?) ON CONFLICT(job_id,stem_name) DO UPDATE SET stem_sha256=excluded.stem_sha256,analyzed_at=excluded.analyzed_at,result_json=excluded.result_json',
      (job_id,stem_name,digest,_utc_now(),json.dumps(result,ensure_ascii=False)))
   results.append({'stem_name':stem_name,'status':'analyzed','stem_sha256':digest,'duration_seconds':measured.get('duration_seconds'),
                   'integrated_lufs':measured.get('integrated_lufs_ebu_r128'),
                   'rms_dbfs':measured.get('rms_dbfs'),
                   'spectral_centroid_hz':measured.get('spectral_centroid_hz_mean'),
                   'specialized_modules':sorted(specialized.keys()),
                   'specialized_summary':specialized_summary})
  except HTTPException: raise
  except Exception as exc:
   results.append({'stem_name':stem_name,'status':'failed','error':str(exc)})
 if not results: raise HTTPException(409,'No recognized stems were available for analysis')
 return {'job_id':job_id,'model_name':job['model_name'],'stem_results':results,
         'analyzed_count':sum(x['status']=='analyzed' for x in results),
         'failed_count':sum(x['status']=='failed' for x in results),
         'method_note':'Each stem is measured independently. Vocals receive optional pYIN melody analysis; drums receive rhythm-grid analysis; bass/other/guitar/piano receive timbre descriptors. Results remain attached to the source-separation job.'}

@app.get('/api/source-separation/jobs/{job_id}/analyses')
def list_separated_stem_analyses(job_id: str,request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   exists=c.execute('SELECT 1 FROM source_separation_jobs WHERE id=? AND owner_user_id=?',(job_id,owner)).fetchone()
   rows=c.execute('SELECT id,stem_name,stem_sha256,analyzed_at,result_json FROM source_stem_analyses WHERE job_id=? AND owner_user_id=? ORDER BY stem_name',(job_id,owner)).fetchall()
  else:
   exists=c.execute('SELECT 1 FROM source_separation_jobs WHERE id=?',(job_id,)).fetchone()
   rows=c.execute('SELECT id,stem_name,stem_sha256,analyzed_at,result_json FROM source_stem_analyses WHERE job_id=? ORDER BY stem_name',(job_id,)).fetchall()
  if not exists: raise HTTPException(404,'Source-separation job not found')
 return [{'analysis_id':r['id'],'stem_name':r['stem_name'],'stem_sha256':r['stem_sha256'],'analyzed_at':r['analyzed_at'],'result':json.loads(r['result_json'])} for r in rows]

@app.get('/api/source-separation/compare')
def compare_separated_stems(job_a: str, job_b: str, stem_name: str,request:Request=None):
 """Compare two already-saved analyses of the same estimated stem type."""
 allowed_stems={'vocals','drums','bass','other','guitar','piano'}
 if stem_name not in allowed_stems:
  raise HTTPException(400,'Unsupported stem name')
 if job_a == job_b:
  raise HTTPException(400,'Choose two different separation jobs')
 owner=_request_owner(request)
 with conn() as c:
  if owner:
   rows=c.execute("""SELECT a.job_id,a.stem_name,a.stem_sha256,a.analyzed_at,a.result_json,
      j.source_file_name,j.model_name,j.source_sha256
      FROM source_stem_analyses a JOIN source_separation_jobs j ON j.id=a.job_id AND j.owner_user_id=?
      WHERE a.job_id IN (?,?) AND a.stem_name=? AND a.owner_user_id=?""",(owner,job_a,job_b,stem_name,owner)).fetchall()
  else:
   rows=c.execute("""SELECT a.job_id,a.stem_name,a.stem_sha256,a.analyzed_at,a.result_json,
      j.source_file_name,j.model_name,j.source_sha256
      FROM source_stem_analyses a JOIN source_separation_jobs j ON j.id=a.job_id
      WHERE a.job_id IN (?,?) AND a.stem_name=?""",(job_a,job_b,stem_name)).fetchall()
 found={r['job_id']:r for r in rows}
 if job_a not in found or job_b not in found:
  raise HTTPException(404,'Both jobs must have a saved analysis for the selected stem. Analyze each job first.')
 def numeric_metrics(row):
  payload=json.loads(row['result_json']); analysis=payload.get('analysis',{}); special=payload.get('specialized_summary',{})
  metrics={}
  keys=['duration_seconds','sample_peak_dbfs','true_peak_dbtp_16x','true_peak_dbfs_4x','rms_dbfs','crest_factor_db',
        'integrated_lufs_ebu_r128','lra_ebu_tech3342_lu','lra_approx_lu','spectral_centroid_hz_mean',
        'spectral_bandwidth_hz_mean','spectral_rolloff_85_hz_mean','spectral_flatness_mean','estimated_tempo_bpm']
  for key in keys:
   value=analysis.get(key)
   if isinstance(value,(int,float)) and not isinstance(value,bool): metrics[key]=value
  for band,values in (analysis.get('frequency_bands') or {}).items():
   value=values.get('energy_percent') if isinstance(values,dict) else None
   if isinstance(value,(int,float)): metrics[f'frequency_bands.{band}.energy_percent']=value
  for key,value in special.items():
   if isinstance(value,(int,float)) and not isinstance(value,bool): metrics[f'specialized.{key}']=value
  return metrics,payload
 ra,rb=found[job_a],found[job_b]
 ma,pa=numeric_metrics(ra); mb,pb=numeric_metrics(rb)
 rows_out=[]
 for key in sorted(set(ma)|set(mb)):
  a,b=ma.get(key),mb.get(key)
  rows_out.append({'metric':key,'job_a_value':a,'job_b_value':b,
                   'difference_b_minus_a':round(b-a,6) if isinstance(a,(int,float)) and isinstance(b,(int,float)) else None})
 def source(row,payload):
  return {'job_id':row['job_id'],'source_file_name':row['source_file_name'],
          'source_sha256':row['source_sha256'],'stem_sha256':row['stem_sha256'],
          'model_name':row['model_name'],'analyzed_at':row['analyzed_at'],
          'duration_seconds':payload.get('analysis',{}).get('duration_seconds')}
 return {'stem_name':stem_name,'job_a':source(ra,pa),'job_b':source(rb,pb),'metrics':rows_out,
         'method_note':'Descriptive comparison of saved model-separated estimates. Differences may reflect source content, duration, model/version, stem bleed and separation artifacts; they are not causal or quality scores. Compare like-for-like stems and review audio by listening.'}

@app.get('/api/source-separation/comparison.csv')
def export_stem_comparison_csv(job_a: str, job_b: str, stem_name: str,request:Request=None):
 result=compare_separated_stems(job_a,job_b,stem_name,request)
 buf=io.StringIO(newline=''); writer=csv.writer(buf)
 writer.writerow(['stem_name','metric','job_a_file','job_a_model','job_a_value','job_b_file','job_b_model','job_b_value','difference_b_minus_a'])
 for item in result['metrics']:
  writer.writerow([stem_name,item['metric'],result['job_a']['source_file_name'],result['job_a']['model_name'],item['job_a_value'],result['job_b']['source_file_name'],result['job_b']['model_name'],item['job_b_value'],item['difference_b_minus_a']])
 from fastapi.responses import Response
 return Response(content='\ufeff'+buf.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename=TNMAA_{stem_name}_Comparison.csv'})

@app.get('/api/source-separation/stem-analyses.csv')
def export_separated_stem_analyses_csv(request:Request=None):
 owner=_request_owner(request)
 with conn() as c:
  if owner: rows=c.execute('SELECT a.job_id,a.stem_name,a.stem_sha256,a.analyzed_at,a.result_json,j.source_file_name,j.model_name FROM source_stem_analyses a JOIN source_separation_jobs j ON j.id=a.job_id AND j.owner_user_id=? WHERE a.owner_user_id=? ORDER BY a.id',(owner,owner)).fetchall()
  else: rows=c.execute('SELECT a.job_id,a.stem_name,a.stem_sha256,a.analyzed_at,a.result_json,j.source_file_name,j.model_name FROM source_stem_analyses a JOIN source_separation_jobs j ON j.id=a.job_id ORDER BY a.id').fetchall()
 if not rows: raise HTTPException(404,'No separated-stem analyses are available yet')
 buf=io.StringIO(newline='');writer=csv.writer(buf)
 writer.writerow(['job_id','source_file_name','model_name','stem_name','stem_sha256','analyzed_at','metric','value'])
 def flatten(value,prefix=''):
  if isinstance(value,dict):
   for k,v in value.items(): yield from flatten(v,f'{prefix}.{k}' if prefix else str(k))
  elif isinstance(value,list):
   for i,v in enumerate(value): yield from flatten(v,f'{prefix}[{i}]')
  elif value is None or isinstance(value,(str,int,float,bool)):
   yield prefix,value
 for row in rows:
  data=json.loads(row['result_json'])
  for key,value in flatten(data):
   writer.writerow([row['job_id'],row['source_file_name'],row['model_name'],row['stem_name'],row['stem_sha256'],row['analyzed_at'],key,value])
 from fastapi.responses import Response
 return Response(content='\\ufeff'+buf.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=TNMAA_Stem_Analyses.csv'})


app.mount('/',StaticFiles(directory=str(ROOT/'frontend'),html=True),name='frontend')

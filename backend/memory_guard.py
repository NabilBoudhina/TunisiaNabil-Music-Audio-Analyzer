"""Lightweight memory diagnostics around isolated TNMAA analysis stages."""
from __future__ import annotations
import gc,logging,os,sys,time
from contextlib import contextmanager
logger=logging.getLogger("tnmaa.memory")
def current_rss_bytes():
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/self/statm","r",encoding="ascii") as f: pages=int(f.read().split()[1])
            return pages*int(os.sysconf("SC_PAGE_SIZE"))
        except Exception: return None
    if sys.platform=="darwin":
        try:
            import resource
            n=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            return n if n>10**9 else n*1024
        except Exception: return None
    return None
def memory_snapshot():
    rss=current_rss_bytes()
    return {"rss_bytes":rss,"rss_mb":round(rss/(1024*1024),2) if rss is not None else None,"pid":os.getpid(),"timestamp":time.time()}
@contextmanager
def analysis_stage(name,collect_after=True):
    before=memory_snapshot(); start=time.monotonic()
    logger.info("analysis_stage_start name=%s memory=%s",name,before)
    try: yield
    except BaseException:
        logger.exception("analysis_stage_failed name=%s memory=%s",name,memory_snapshot()); raise
    finally:
        if collect_after: gc.collect()
        logger.info("analysis_stage_end name=%s elapsed_seconds=%.3f before=%s after=%s",name,time.monotonic()-start,before,memory_snapshot())

"""Bounded subprocess supervision for memory-isolated TNMAA analysis jobs."""
from __future__ import annotations
import asyncio, logging, os, signal, sys
logger=logging.getLogger("tnmaa.worker_supervisor")
async def run_worker_with_retries(command, *, cwd, max_restarts=1, timeout_seconds=3600, env=None, on_attempt=None):
    if max_restarts<0 or max_restarts>2: raise ValueError("max_restarts must be between 0 and 2")
    last_code=None
    for attempt in range(max_restarts+1):
        if on_attempt: await on_attempt(attempt+1)
        proc=await asyncio.create_subprocess_exec(*command,cwd=str(cwd),env=env or os.environ.copy(),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,start_new_session=(os.name=="posix"))
        try: stdout,stderr=await asyncio.wait_for(proc.communicate(),timeout=timeout_seconds)
        except asyncio.TimeoutError:
            if proc.returncode is None:
                if os.name=="posix":
                    try: os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError: pass
                else: proc.terminate()
                try: await asyncio.wait_for(proc.wait(),timeout=5)
                except asyncio.TimeoutError: proc.kill(); await proc.wait()
            last_code=proc.returncode
            if attempt<max_restarts: continue
            raise RuntimeError("Analysis worker timed out after bounded restart policy")
        last_code=proc.returncode
        if last_code==0: return {"returncode":0,"attempts":attempt+1,"recovered":attempt>0}
        logger.error("analysis worker failed (attempt %s, code %s): %s",attempt+1,last_code,stderr.decode(errors="replace")[-4000:])
    raise RuntimeError(f"Analysis worker exited abnormally after {max_restarts+1} attempt(s), code={last_code}")
def default_worker_command(module,*args): return [sys.executable,"-m",module,*args]

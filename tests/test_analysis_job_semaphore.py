import asyncio
from unittest.mock import patch

from backend import main as api


def test_analysis_jobs_are_serialized_per_api_process():
    async def run():
        active = 0
        peak = 0

        async def fake_worker(command, **kwargs):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0.02)

                class Outcome:
                    returncode = 0

                return Outcome()
            finally:
                active -= 1

        class DummyContext:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def execute(self, *args):
                return None

        async def one(job_id):
            await api._run_analysis_job(job_id)

        # This test isolates the in-process semaphore. SQLite leasing is
        # covered by test_multi_api_worker_claims.py. Each synthetic job
        # receives a successful lease so the test reaches the worker.
        with patch.object(api, "claim_job_fenced", return_value=1), \
             patch.object(api, "renew_lease", return_value=True), \
             patch.object(api, "release_lease"), \
             patch.object(api, "run_worker_with_retries", side_effect=fake_worker), \
             patch.object(api, "conn") as mock_conn:
            mock_conn.return_value = DummyContext()
            await asyncio.gather(*(one(str(i)) for i in range(4)))

        return peak

    assert asyncio.run(run()) == 1

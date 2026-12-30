import os
from services.job_reconciliation import reconcile_interrupted_job
from services.production_activity import scan_production_activity
from services.production_lock import ProductionLock
from services.job_restoration import restore_saved_jobs
from services.restart_recovery import assess_restored_job
import subprocess
import psutil
import threading
import uuid
from pathlib import Path
from datetime import datetime

from services.job_metadata import save_job_metadata

ROOT = Path(__file__).resolve().parents[2]

JOB_ROOT = ROOT / "outputs" / "studio_jobs"


class ProductionJob:

    def __init__(self, command, episode, job_root=None):

        self.id = uuid.uuid4().hex

        self.episode = episode

        self.command = list(command)

        self.status = "pending"

        self.returncode = None

        self.error = None

        self.started_at = None

        self.finished_at = None

        self.process = None
        self.process_created_at = None

        self.thread = None

        self.lock = threading.Lock()

        base = (
            Path(job_root)
            if job_root is not None
            else JOB_ROOT
        )

        self.production_lock = ProductionLock(
            base / "production.lock"
        )

        self.folder = base / self.id

        self.folder.mkdir(
            parents=True,
            exist_ok=False
        )

        self.log_path = self.folder / "production.log"

        self._persist_metadata()

    def _persist_metadata(self):

        metadata = {
            "job_id": self.id,
            "episode": self.episode,
            "command": list(self.command),
            "status": self.status,
            "returncode": self.returncode,
            "error": self.error,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "process_id": (
                self.process.pid
                if self.process is not None
                else None
            ),
            "process_created_at": self.process_created_at,
            "log_path": str(self.log_path)
        }

        save_job_metadata(
            self.folder,
            metadata
        )


    def start(self):

        with self.lock:

            if self.status != "pending":

                raise RuntimeError("Job already started")

            self.production_lock.acquire()

            try:

                if any(
                    Path(argument).name.lower() in (
                        "production_main.py",
                        "multiscene_production_engine.py"
                    )
                    for argument in self.command
                ):

                    activity = scan_production_activity()

                    if not activity["clear"]:

                        raise RuntimeError(
                            "Existing or uncertain production activity detected"
                        )

                self.status = "running"

                self.started_at = datetime.now().isoformat()

                self._persist_metadata()

                self.thread = threading.Thread(
                    target=self._execute,
                    daemon=True
                )

                self.thread.start()

            except Exception as error:

                self.status = "failed"

                self.error = str(error)

                self.finished_at = datetime.now().isoformat()

                try:

                    self._persist_metadata()

                finally:

                    self.production_lock.release()

                raise

        return self

    def _execute(self):

        code = None

        error_message = None

        try:

            with self.log_path.open(
                "w",
                encoding="utf-8"
            ) as log:

                self.process = subprocess.Popen(
                    self.command,
                    cwd=str(ROOT),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    shell=False,
                    env={
                        **os.environ,
                        "PYTHONUTF8": "1",
                        "PYTHONIOENCODING": "utf-8"
                    }
                )

                with self.lock:

                    try:

                        self.process_created_at = (
                            psutil.Process(
                                self.process.pid
                            ).create_time()
                        )

                    except (psutil.Error, OSError):

                        self.process_created_at = None

                    self._persist_metadata()

                code = self.process.wait()

        except Exception as error:

            error_message = str(error)

        finally:

            try:

                if self.process is not None:

                    if self.process.poll() is None:

                        code = self.process.wait()

                with self.lock:

                    self.returncode = code

                    self.error = error_message

                    self.status = (
                        "completed"
                        if code == 0 and error_message is None
                        else "failed"
                    )

                    self.finished_at = (
                        datetime.now().isoformat()
                    )

                    self._persist_metadata()

            finally:

                self.production_lock.release()

    def snapshot(self):

        with self.lock:

            return {
                "job_id": self.id,
                "episode": self.episode,
                "status": self.status,
                "returncode": self.returncode,
                "error": self.error,
                "started_at": self.started_at,
                "finished_at": self.finished_at,
                "log_path": str(self.log_path)
            }

    def read_logs(self, max_chars=20000):

        if not self.log_path.exists():
            return ""

        with self.log_path.open("rb") as log:

            log.seek(0, 2)

            size = log.tell()

            log.seek(max(0, size - max_chars))

            return log.read().decode(
                "utf-8",
                errors="replace"
            )

    def wait(self, timeout=None):

        if self.thread is not None:

            self.thread.join(timeout)

        return self.snapshot()


class ProductionManager:

    def __init__(self, job_root=None):

        self.jobs = {}

        self.lock = threading.Lock()

        self.job_root = job_root

        base = (
            Path(job_root)
            if job_root is not None
            else JOB_ROOT
        )

        restored, errors = restore_saved_jobs(base)

        self.jobs.update(restored)

        self.restoration_errors = errors

    def list_jobs(self):

        with self.lock:

            return [
                job.snapshot()
                for job in self.jobs.values()
            ]

    def assess_recovery(self, job_id):

        with self.lock:

            job = self.jobs.get(job_id)

            if job is None:

                raise ValueError("Production job not found")

            if not hasattr(job, "metadata"):

                raise ValueError("Job is not a restored job")

            return assess_restored_job(job)


    def reconcile_job(self, job_id, confirmed=False):

        with self.lock:

            job = self.jobs.get(job_id)

            if job is None:

                raise ValueError("Production job not found")

            if not hasattr(job, "metadata"):

                raise RuntimeError(
                    "Only restored jobs can be reconciled"
                )

            return reconcile_interrupted_job(
                job,
                confirmed=confirmed
            )


    def launch(self, command, episode):

        with self.lock:

            for job in self.jobs.values():

                if job.snapshot()["status"] == "running":

                    raise RuntimeError(
                        "Another production job is running"
                    )

            job = ProductionJob(
                command,
                episode,
                self.job_root
            )

            try:

                job.start()

            except Exception as error:

                with job.lock:

                    job.status = "failed"

                    job.error = str(error)

                    job.finished_at = datetime.now().isoformat()

                    job._persist_metadata()

                raise

            self.jobs[job.id] = job

            return job

    def get(self, job_id):

        with self.lock:

            return self.jobs.get(job_id)

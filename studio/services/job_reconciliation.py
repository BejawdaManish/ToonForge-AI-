from datetime import datetime

from services.job_metadata import (
    load_job_metadata,
    save_job_metadata
)

from services.process_detector import inspect_process

from services.production_activity import (
    scan_production_activity
)

from services.production_lock import ProductionLock


def reconcile_interrupted_job(job, confirmed=False):

    if confirmed is not True:

        raise RuntimeError(
            "Manual confirmation is required"
        )

    with ProductionLock(
        job.folder.parent / "production.lock"
    ):

        metadata = load_job_metadata(job.folder)

        if metadata["status"] not in ("pending", "running"):

            raise RuntimeError(
                "Job is not in an interrupted state"
            )

        process = inspect_process(
            metadata.get("process_id"),
            metadata.get("process_created_at")
        )

        if process["status"] not in (
            "stopped",
            "identity_mismatch"
        ):

            raise RuntimeError(
                "Original process is active or uncertain"
            )

        activity = scan_production_activity()

        if not activity["clear"]:

            raise RuntimeError(
                "Existing or uncertain production activity detected"
            )

        metadata["previous_status"] = metadata["status"]

        metadata["status"] = "failed"

        metadata["error"] = (
            "Interrupted production manually reconciled"
        )

        metadata["finished_at"] = datetime.now().isoformat()

        metadata["reconciled_at"] = metadata["finished_at"]

        metadata["returncode"] = None

        save_job_metadata(job.folder, metadata)

        job.metadata = load_job_metadata(job.folder)

        return job.snapshot()

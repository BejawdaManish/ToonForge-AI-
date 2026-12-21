from services.process_detector import inspect_process

from services.production_activity import (
    scan_production_activity
)


def assess_restored_job(job):

    metadata = job.metadata

    status = metadata["status"]

    result = {
        "job_id": job.id,
        "episode": job.episode,
        "saved_status": status,
        "recovery_allowed": False,
        "manual_confirmation_required": False,
        "reason": None
    }

    if status == "completed":

        result["reason"] = "Completed production is protected"

        return result

    if status not in ("pending", "running", "failed"):

        result["reason"] = "Unsupported production state"

        return result

    if status in ("pending", "running"):

        process = inspect_process(
            metadata.get("process_id"),
            metadata.get("process_created_at")
        )

        result["process"] = process

        if process["status"] == "running":

            result["reason"] = "Original process may still be active"

            return result

        if process["status"] == "unknown":

            result["reason"] = "Original process state is uncertain"

            result["manual_confirmation_required"] = True

            return result

    activity = scan_production_activity()

    result["activity"] = activity

    if not activity["clear"]:

        result["reason"] = "Production activity detected"

        return result

    if status in ("pending", "running"):

        result["manual_confirmation_required"] = True

        result["reason"] = (
            "Possible interrupted production. "
            "Manual verification required."
        )

        return result

    result["recovery_allowed"] = True

    result["reason"] = "Eligible for checkpoint validation"

    return result

import psutil


def inspect_process(process_id, expected_created_at=None):

    result = {
        "process_id": process_id,
        "status": "unknown",
        "safe_to_resume": False,
        "reason": None
    }

    if (
        not isinstance(process_id, int)
        or isinstance(process_id, bool)
        or process_id <= 0
    ):

        result["reason"] = "Missing or invalid process ID"

        return result

    try:

        process = psutil.Process(process_id)

        created_at = process.create_time()

        result["created_at"] = created_at

        result["process_name"] = process.name()

        if expected_created_at is not None:

            if abs(created_at - expected_created_at) > 0.1:

                result["status"] = "identity_mismatch"

                result["reason"] = "Process ID has been reused"

                return result

        if process.is_running():

            result["status"] = "running"

            result["reason"] = "Process is still active"

        else:

            result["status"] = "stopped"

            result["reason"] = "Process is no longer active"

    except psutil.NoSuchProcess:

        result["status"] = "stopped"

        result["reason"] = "Process does not exist"

    except psutil.AccessDenied:

        result["reason"] = "Process access denied"

    except (psutil.Error, OSError) as error:

        result["reason"] = str(error)

    return result

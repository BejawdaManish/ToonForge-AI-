import json
import os
import uuid

from pathlib import Path


SCHEMA_VERSION = 1


def save_job_metadata(folder, metadata):

    folder = Path(folder)

    folder.mkdir(parents=True, exist_ok=True)

    target = folder / "job.json"

    temporary = folder / (
        "job_" + uuid.uuid4().hex + ".tmp"
    )

    payload = dict(metadata)

    payload["schema_version"] = SCHEMA_VERSION

    try:

        with temporary.open("w", encoding="utf-8") as file:

            json.dump(
                payload,
                file,
                indent=4,
                ensure_ascii=False
            )

            file.flush()

            os.fsync(file.fileno())

        os.replace(temporary, target)

    finally:

        if temporary.exists():

            temporary.unlink()

    return target


def load_job_metadata(folder):

    folder = Path(folder)

    path = folder / "job.json"

    data = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    if data.get("schema_version") != SCHEMA_VERSION:

        raise ValueError("Unsupported metadata schema")

    required = {
        "job_id",
        "episode",
        "command",
        "status"
    }

    if not required.issubset(data):

        raise ValueError("Incomplete job metadata")

    if data["job_id"] != folder.name:

        raise ValueError("Job identity mismatch")

    if data["status"] not in {
        "pending",
        "running",
        "completed",
        "failed"
    }:

        raise ValueError("Invalid job status")

    if (
        not isinstance(data["command"], list)
        or not data["command"]
        or not all(
            isinstance(value, str)
            for value in data["command"]
        )
    ):

        raise ValueError("Invalid production command")

    return data


def scan_job_metadata(job_root):

    job_root = Path(job_root)

    jobs = []

    errors = []

    if not job_root.exists():

        return jobs, errors

    for folder in sorted(job_root.iterdir()):

        if not folder.is_dir():

            continue

        if not (folder / "job.json").is_file():

            continue

        try:

            jobs.append(
                load_job_metadata(folder)
            )

        except (OSError, ValueError, TypeError) as error:

            errors.append({
                "folder": str(folder),
                "error": str(error)
            })

    return jobs, errors

from pathlib import Path

from services.job_metadata import (
    load_job_metadata,
    scan_job_metadata
)

from services.production_retry import (
    get_original_settings
)


class RestoredProductionJob:

    def __init__(self, folder):

        self.folder = Path(folder)

        self.metadata = load_job_metadata(
            self.folder
        )

        self.id = self.metadata["job_id"]

        self.episode = self.metadata["episode"]

        self.command = list(
            self.metadata["command"]
        )

        self.log_path = (
            self.folder / "production.log"
        )

    def snapshot(self):

        return {
            "job_id": self.id,
            "episode": self.episode,
            "status": self.metadata["status"],
            "returncode": self.metadata.get("returncode"),
            "error": self.metadata.get("error"),
            "started_at": self.metadata.get("started_at"),
            "finished_at": self.metadata.get("finished_at"),
            "process_id": self.metadata.get("process_id"),
            "log_path": str(self.log_path)
        }

    def original_settings(self):

        settings = get_original_settings(
            self.command
        )

        if settings["episode"] != self.episode:

            raise ValueError(
                "Restored episode identity mismatch"
            )

        return settings

    def read_logs(self, max_chars=20000):

        if not self.log_path.is_file():

            return ""

        with self.log_path.open("rb") as log:

            log.seek(0, 2)

            size = log.tell()

            log.seek(max(0, size - max_chars))

            return log.read().decode(
                "utf-8",
                errors="replace"
            )


def restore_saved_jobs(job_root):

    root = Path(job_root)

    records, errors = scan_job_metadata(root)

    jobs = {}

    for record in records:

        try:

            job = RestoredProductionJob(
                root / record["job_id"]
            )

            jobs[job.id] = job

        except (OSError, ValueError, TypeError) as error:

            errors.append({
                "job_id": record["job_id"],
                "error": str(error)
            })

    return jobs, errors

import json
import re

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

EPISODES = ROOT / "outputs" / "episodes"

STAGES = (
    "story",
    "audio",
    "cast",
    "animation",
    "camera",
    "environment",
    "render",
    "subtitle",
    "quality"
)


def read_checkpoint(episode, episodes_root=None):

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", episode):
        raise ValueError("Invalid episode ID")

    base = (
        Path(episodes_root)
        if episodes_root is not None
        else EPISODES
    )

    folder = base / episode

    checkpoint_path = folder / "reports" / "checkpoint.json"

    video = folder / "final.mp4"

    result = {
        "episode": episode,
        "exists": folder.is_dir(),
        "checkpoint_exists": checkpoint_path.is_file(),
        "status": "NOT_STARTED",
        "completed_stages": 0,
        "total_stages": len(STAGES),
        "progress": 0.0,
        "recovery_stage": None,
        "can_resume": False,
        "final_video_exists": (
            video.is_file() and video.stat().st_size > 0
        ),
        "story_mode": None,
        "manual_story": None,
        "prompt": None,
        "stages": [],
        "error": None
    }

    if not folder.exists():
        return result

    if not checkpoint_path.is_file():

        result["status"] = "MISSING_CHECKPOINT"

        return result

    try:

        checkpoint = json.loads(
            checkpoint_path.read_text(
                encoding="utf-8-sig"
            )
        )

        if not isinstance(checkpoint, dict):
            raise ValueError("Invalid checkpoint structure")

        if checkpoint.get("episode") != episode:
            raise ValueError("Checkpoint episode mismatch")

        saved_stages = checkpoint.get("stages", {})

        if not isinstance(saved_stages, dict):
            raise ValueError("Invalid stage structure")

        result["story_mode"] = checkpoint.get("story_mode")

        result["manual_story"] = checkpoint.get("manual_story")

        result["prompt"] = checkpoint.get("prompt")

        recovery_stage = None

        for stage in STAGES:

            entry = saved_stages.get(stage, {})

            status = entry.get("status", "PENDING")

            result["stages"].append({
                "stage": stage,
                "status": status,
                "execution_time": entry.get(
                    "execution_time", 0
                )
            })

            if status == "COMPLETED":

                result["completed_stages"] += 1

            elif recovery_stage is None:

                recovery_stage = stage

        result["progress"] = round(
            result["completed_stages"]
            / len(STAGES) * 100,
            2
        )

        if recovery_stage is None:

            if result["final_video_exists"]:

                result["status"] = "COMPLETED"

            else:

                result["status"] = "MISSING_FINAL_VIDEO"

        else:

            result["status"] = checkpoint.get(
                "status", "INCOMPLETE"
            )

            result["recovery_stage"] = recovery_stage

            result["can_resume"] = (
                result["story_mode"] == "MANUAL"
                and isinstance(result["manual_story"], dict)
                and bool(result["prompt"])
            )

    except Exception as error:

        result["status"] = "INVALID_CHECKPOINT"

        result["can_resume"] = False

        result["error"] = str(error)

    return result

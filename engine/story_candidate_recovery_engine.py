import json
from pathlib import Path
from copy import deepcopy


def load_recovery_candidate(report_directory, validator, language="en"):

    path = Path(report_directory) / "best_story_candidate.json"

    if not path.is_file():
        return None

    candidate = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    story = deepcopy(candidate["story"])
    review = deepcopy(candidate["review"])

    validator(story, language)

    if review.get("approved"):
        raise ValueError(
            "Approved stories do not require manual recovery"
        )

    return {
        "story": story,
        "report": {
            "status": "MANUAL_REVIEW_REQUIRED",
            "quality_score": review["quality_score"],
            "attempts": candidate.get("attempt", 0),
            "review": review
        }
    }

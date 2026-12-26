import json

from pathlib import Path

from production_story_engine import validate_story


def load_manual_story(path, language="en"):

    source = Path(path).resolve()

    if not source.is_file():
        raise FileNotFoundError(
            f"Story file not found: {source}"
        )

    story = json.loads(
        source.read_text(encoding="utf-8-sig")
    )

    validate_manual_story(story, language)

    return story


def validate_manual_story(story, language, hindi_hinglish=None):

    validate_story(
        story,
        language,
        hindi_hinglish=hindi_hinglish
    )

    if len(story["dialogue"]) != 6:
        raise ValueError(
            "Manual story requires exactly six dialogues"
        )

    if story["dialogue"][0]["speaker"] != "A":
        raise ValueError("Speaker A must start")

    lengths = [
        len(line["text"].split())
        for line in story["dialogue"]
    ]

    if any(n < 3 or n > 12 for n in lengths):
        raise ValueError(
            "Each dialogue requires 3 to 12 words"
        )

    if sum(lengths) > 60:
        raise ValueError("Maximum 60 spoken words")

    return story


def import_manual_story(config, story):

    validate_manual_story(story, config.language)

    config.prepare()

    temporary = config.story.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            story,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(config.story)

    report = {
        "episode": config.episode_id,
        "mode": "MANUAL",
        "status": "PASSED",
        "structural_validation": "PASSED",
        "quality_score": None,
        "title": story["title"],
        "dialogues": len(story["dialogue"]),
        "source": "User-supplied script"
    }

    report_path = (
        config.reports / "story_quality_report.json"
    )

    temporary_report = report_path.with_suffix(".tmp")

    temporary_report.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary_report.replace(report_path)

    print("=" * 60)
    print("MANUAL STORY IMPORT")
    print("=" * 60)
    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])
    print("DIALOGUES:", len(story["dialogue"]))
    print("OLLAMA: BYPASSED")
    print("VALIDATION: PASSED")
    print("OUTPUT:", config.story)
    print("TOONFORGE MANUAL STORY SUCCESS")

    return story
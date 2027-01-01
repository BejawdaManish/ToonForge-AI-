import argparse
import json
import re

from subtitle_text_engine import resolve_subtitle_text, format_subtitle

from production_config import (
    ProductionConfig,
    ENVIRONMENTS
)

from production_story_quality_engine import (
    generate_quality_story
)


EMOTIONS = [
    "neutral",
    "happy",
    "sad",
    "angry",
    "surprised",
    "confused"
]

ACTIONS = ["idle", "talk", "gesture", "nod"]

CAMERAS = [
    "auto",
    "wide",
    "medium",
    "close_up",
    "reaction",
    "ots",
    "side",
    "rear"
]


SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "title",
        "environment",
        "dialogue"
    ],
    "properties": {
        "title": {
            "type": "string"
        },
        "environment": {
            "type": "string",
            "enum": list(ENVIRONMENTS)
        },
        "dialogue": {
            "type": "array",
            "minItems": 4,
            "maxItems": 8,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "speaker",
                    "text",
                    "emotion",
                    "action",
                    "camera"
                ],
                "properties": {
                    "speaker": {
                        "type": "string",
                        "enum": ["A", "B"]
                    },
                    "text": {
                        "type": "string"
                    },
                    "subtitle_text": {
                        "type": "string"
                    },
                    "emotion": {
                        "type": "string",
                        "enum": EMOTIONS
                    },
                    "action": {
                        "type": "string",
                        "enum": ACTIONS
                    },
                    "camera": {
                        "type": "string",
                        "enum": CAMERAS
                    }
                }
            }
        }
    }
}


# ===================================
# STORY VALIDATION
# ===================================

def validate_story(story, language, hindi_hinglish=None):

    if hindi_hinglish is not None and type(hindi_hinglish) is not bool:
        raise ValueError("Invalid Hindi and Hinglish configuration")


    if not isinstance(story, dict):
        raise ValueError("Invalid story")

    if not isinstance(story.get("title"), str):
        raise ValueError("Invalid title")

    if not story["title"].strip():
        raise ValueError("Empty title")

    if story.get("environment") not in ENVIRONMENTS:
        raise ValueError("Invalid environment")

    dialogue = story.get("dialogue")

    if not isinstance(dialogue, list):
        raise ValueError("Invalid dialogue")

    if not 4 <= len(dialogue) <= 8:
        raise ValueError("Expected 4 to 8 dialogues")

    total_words = 0
    previous_speaker = None
    speakers = set()

    for line in dialogue:

        if not isinstance(line, dict):
            raise ValueError("Invalid dialogue line")

        speaker = line.get("speaker")

        if speaker not in ("A", "B"):
            raise ValueError("Invalid speaker")

        if speaker == previous_speaker:
            raise ValueError("Speakers must alternate")

        previous_speaker = speaker
        speakers.add(speaker)

        text = line.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty dialogue")

        if "subtitle_text" in line:
            format_subtitle(resolve_subtitle_text(line, language))

        words = len(text.split())

        if words > 14:
            raise ValueError("Dialogue too long")

        total_words += words

        if line.get("emotion") not in EMOTIONS:
            raise ValueError("Invalid emotion")

        if line.get("action") not in ACTIONS:
            raise ValueError("Invalid action")

        if line.get("camera") not in CAMERAS:
            raise ValueError("Invalid camera")

        if language == "hi":

            if not re.search(r"[\u0900-\u097F]", text):

                import os

                hinglish_enabled = (
                    os.getenv(
                        "TOONFORGE_HINDI_HINGLISH_SPEECH", "0"
                    ) == "1"
                    if hindi_hinglish is None
                    else hindi_hinglish
                )

                if not hinglish_enabled:

                    raise ValueError(
                        "Hindi dialogue must use Devanagari"
                    )

                from hinglish_language_detection_engine import (
                    HinglishLanguageDetectionEngine
                )

                detection = (
                    HinglishLanguageDetectionEngine.detect(text)
                )

                if detection["language"] not in (
                    "roman_hindi",
                    "roman_hinglish"
                ):

                    raise ValueError(
                        "Expected Hindi or recognized Hinglish dialogue"
                    )

                format_subtitle(
                    resolve_subtitle_text(line, language)
                )

        elif language == "en":

            if re.search(r"[\u0900-\u097F]", text):
                raise ValueError(
                    "Expected English dialogue"
                )

    if speakers != {"A", "B"}:
        raise ValueError("Both speakers are required")

    if total_words > 65:
        raise ValueError("Story exceeds 65 spoken words")

    return story


# ===================================
# QUALITY-DRIVEN STORY GENERATION
# ===================================

def generate_story(prompt, config):

    if config.language != "en":

        raise ValueError(
            "Production currently supports English only"
        )

    config.prepare()

    report_path = (
        config.reports / "story_quality_report.json"
    )

    report_path.unlink(missing_ok=True)

    print("=" * 60)
    print("TOONFORGE QUALITY STORY ENGINE")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("MODEL:", config.model)
    print("LANGUAGE:", config.language)
    print("PROMPT:", prompt)

    story, report = generate_quality_story(
        prompt=prompt,
        config=config,
        schema=SCHEMA,
        validator=validate_story
    )

    validate_story(story, config.language)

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

    temporary_report = report_path.with_suffix(".tmp")

    temporary_report.write_text(
        json.dumps(
            report,
            indent=4
        ),
        encoding="utf-8"
    )

    temporary_report.replace(report_path)

    print("\n" + "=" * 60)
    print("PRODUCTION STORY SUMMARY")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])
    print("LANGUAGE:", config.language)
    print("ENVIRONMENT:", story["environment"])
    print("DIALOGUES:", len(story["dialogue"]))
    print("SPEAKERS:", 2)
    print("ATTEMPTS:", report["attempts"])
    print("QUALITY SCORE:", report["quality_score"])
    print("VALIDATION: PASSED")

    print("\nGENERATED DIALOGUE:")

    for index, line in enumerate(
        story["dialogue"],
        start=1
    ):

        print(
            f'{index}. {line["speaker"]}: '
            f'{line["text"]}'
        )

    print("\nOUTPUT:", config.story)
    print("QUALITY REPORT:", report_path)

    print("=" * 60)
    print("TOONFORGE PRODUCTION STORY SUCCESS")
    print("=" * 60)

    return story


# ===================================
# COMMAND LINE INTERFACE
# ===================================

def main():

    parser = argparse.ArgumentParser(
        description="ToonForge English Quality Story Director"
    )

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--prompt",
        required=True
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--model",
        default="qwen2.5:7b"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        model=args.model
    )

    generate_story(
        args.prompt,
        config
    )


if __name__ == "__main__":
    main()
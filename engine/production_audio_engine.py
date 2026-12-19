import argparse
import json

import audio_engine as engine

from production_config import ProductionConfig
from production_story_engine import validate_story


def generate_production_audio(config):

    if config.language != "en":
        raise ValueError("Production audio currently supports English only")

    if not config.story.is_file():
        raise FileNotFoundError(config.story)

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    validate_story(story, "en")

    config.prepare()

    # English voice configuration
    engine.LANGUAGE = "en"

    engine.MODELS = {
        "A": "en_US-ryan-medium",
        "B": "en_US-lessac-medium"
    }

    engine.FPS = config.fps
    engine.SAMPLE_RATE = config.sample_rate

    print("=" * 60)
    print("TOONFORGE PRODUCTION AUDIO")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])
    print("LANGUAGE:", config.language)
    print("VOICE A:", engine.MODELS["A"])
    print("VOICE B:", engine.MODELS["B"])
    print("DIALOGUES:", len(story["dialogue"]))

    manifest = engine.generate_audio(
        story["dialogue"],
        config.audio
    )

    if manifest["total_lines"] != len(story["dialogue"]):
        raise RuntimeError("Dialogue count mismatch")

    if manifest["total_cues"] <= 0:
        raise RuntimeError("No mouth cues generated")

    if manifest["speakers"] != ["A", "B"]:
        raise RuntimeError("Speaker mismatch")

    print("=" * 60)
    print("PRODUCTION AUDIO VALIDATION: PASSED")
    print("OUTPUT:", config.audio)
    print("TOONFORGE PRODUCTION AUDIO SUCCESS")
    print("=" * 60)

    return manifest


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language="en"
    )

    generate_production_audio(config)


if __name__ == "__main__":
    main()
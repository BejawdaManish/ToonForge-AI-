import bpy
import sys
import os
import json
import time
import argparse

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

import dialogue_sync_engine

from production_config import ProductionConfig
from natural_animation_config import NaturalAnimationConfig
from multiscene_story_structure import validate_production_story as validate_story

from production_animation_engine import (
    build_production_animation
)


def run_production_animation(config):

    started = time.perf_counter()

    config.prepare()

    report_path = (
        config.reports / "animation_report.json"
    )

    blend_path = (
        config.animation / "conversation.blend"
    )

    report_path.unlink(missing_ok=True)

    print("=" * 60)
    print("TOONFORGE UNIFIED PRODUCTION ANIMATION")
    print("=" * 60)

    print("EPISODE:", config.episode_id)

    # Stage 1: Load story and cast

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    validate_story(story, config.language)

    cast = json.loads(
        config.cast.read_text(encoding="utf-8-sig")
    )

    if cast["episode"] != config.episode_id:
        raise RuntimeError("Episode mismatch")

    for key in ("title", "environment"):
        if cast[key] != story[key]:
            raise RuntimeError(f"Cast {key} mismatch")

    if cast["language"] != config.language:
        raise RuntimeError("Cast language mismatch")

    characters = [
        (
            character["actor_id"],
            character["character_id"]
        )
        for character in cast["characters"]
    ]

    if not 1 <= len(characters) <= 5:
        raise RuntimeError("Expected one to five characters")

    for character in cast["characters"]:

        if character["actor_id"] != character["speaker"]:
            raise RuntimeError("Actor speaker mismatch")

        asset = ROOT / character["asset"]

        if not asset.is_file():
            raise FileNotFoundError(asset)

    # Stage 2: Load episode-specific audio

    print("\nSTAGE: EPISODE AUDIO VALIDATION")

    original_audio_root = dialogue_sync_engine.AUDIO

    try:

        dialogue_sync_engine.AUDIO = config.root

        manifest, timeline, cues, audio_path = (
            dialogue_sync_engine.load_audio_data("audio")
        )

    finally:

        dialogue_sync_engine.AUDIO = original_audio_root

    if manifest["fps"] != config.fps:
        raise RuntimeError("FPS mismatch")

    if manifest["sample_rate"] != config.sample_rate:
        raise RuntimeError("Sample rate mismatch")

    if len(timeline) != len(story["dialogue"]):
        raise RuntimeError("Dialogue count mismatch")

    for line, expected in zip(
        timeline, story["dialogue"]
    ):

        for key in ("speaker", "text", "emotion"):

            if line[key] != expected[key]:
                raise RuntimeError(
                    f"Story and audio mismatch: {key}"
                )

    if not set(manifest["speakers"]).issubset(
        a for a, _ in characters
    ):
        raise RuntimeError("Cast and audio mismatch")

    print("CAST AND AUDIO VALIDATION: PASSED")

    # Stage 3: Configure Blender

    animation_environment = (
        NaturalAnimationConfig.production_environment()
    )

    animation_config = NaturalAnimationConfig.resolve(
        animation_environment
    )

    os.environ.update(animation_environment)

    print("NATURAL ANIMATION CONFIGURATION")
    print("MASTER ENABLED:", animation_config["master_enabled"])
    print("ENABLED FEATURES:", animation_config["enabled_features"])
    print("TOTAL FEATURES:", animation_config["total_features"])

    for name, enabled in animation_config["features"].items():

        print(name, ":", enabled)

    os.environ["TOONFORGE_EXPRESSIVE"] = (
        "1" if config.expressive else "0"
    )

    bpy.ops.wm.read_factory_settings(
        use_empty=True
    )

    scene = bpy.context.scene

    scene.render.threads_mode = "FIXED"
    scene.render.threads = config.threads

    scene.render.resolution_x = config.resolution[0]
    scene.render.resolution_y = config.resolution[1]
    scene.render.resolution_percentage = 100

    # Stage 4: Build unified animation

    from multiscene_story_structure import plan_scene_locomotion

    locomotion_instructions = plan_scene_locomotion(
        story,
        manifest
    )

    print("SCENE LOCOMOTION PLAN:", locomotion_instructions)

    actors, report = build_production_animation(
        scene,
        characters,
        manifest,
        timeline,
        cues,
        audio_path,
        locomotion_instructions=locomotion_instructions
    )

    # Stage 5: Final validation

    summary = report["summary"]

    if summary["failed"] != 0:
        raise RuntimeError("Animation validation failed")

    if summary["frames"] != manifest["total_frames"]:
        raise RuntimeError("Frame count mismatch")

    if summary["actors"] != len(characters):
        raise RuntimeError("Actor count mismatch")

    if summary["collision_frames"] != 0:
        raise RuntimeError("Character collision detected")

    if summary["audio_tracks"] != 1:
        raise RuntimeError("Invalid audio track count")

    # Stage 6: Save episode animation

    scene["toonforge_episode"] = config.episode_id
    scene["toonforge_title"] = story["title"]
    scene["toonforge_environment"] = story["environment"]
    scene["toonforge_language"] = config.language

    scene.frame_set(1)

    bpy.context.preferences.filepaths.save_version = 0

    bpy.ops.wm.save_as_mainfile(
        filepath=str(blend_path)
    )

    if not blend_path.is_file():
        raise RuntimeError("Animation save failed")

    summary["execution_time"] = round(
        time.perf_counter() - started, 3
    )

    report["natural_animation"] = animation_config

    report["episode"] = config.episode_id
    report["title"] = story["title"]
    report["characters"] = cast["characters"]
    report["blend"] = str(blend_path)

    temporary = report_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(report_path)

    print("\n" + "=" * 60)
    print("UNIFIED PRODUCTION ANIMATION SUMMARY")
    print("=" * 60)

    for key, value in summary.items():
        print(key.upper(), ":", value)

    print("EPISODE:", config.episode_id)
    print("BLEND:", blend_path)
    print("REPORT:", report_path)
    print("TOONFORGE UNIFIED ANIMATION SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=8
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        threads=args.threads
    )

    run_production_animation(config)


if __name__ == "__main__":
    main()
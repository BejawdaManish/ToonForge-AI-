import sys
import json
import time
import shutil
import argparse
import hashlib

from pathlib import Path

ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT / "engine"))

from production_config import ProductionConfig
from advanced_voice_config import AdvancedVoiceConfig
from production_storage_engine import cleanup_render_frames

from production_checkpoint_engine import (
    run_pipeline,
    find_recovery_stage
)

from production_recovery_engine import (
    STAGES,
    inspect_production,
    fingerprint
)


def finalize_episode(config, checkpoint):

    if checkpoint["status"] != "COMPLETED":
        raise RuntimeError("Production incomplete")

    if find_recovery_stage(config, checkpoint) is not None:
        raise RuntimeError("Checkpoint validation failed")

    quality = json.loads(
        (config.reports / "quality_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    if quality["status"] != "PASSED":
        raise RuntimeError("Quality validation failed")

    if quality["summary"]["failed"] != 0:
        raise RuntimeError("Quality checks failed")

    source = config.renders / "subtitled_video.mp4"

    expected_hash = quality["video_sha256"]

    if fingerprint(source) != expected_hash:
        raise RuntimeError("Source fingerprint mismatch")

    destination = config.final_video

    temporary = destination.with_suffix(".tmp.mp4")

    shutil.copy2(source, temporary)

    if fingerprint(temporary) != expected_hash:

        temporary.unlink(missing_ok=True)

        raise RuntimeError("Final video copy failed")

    temporary.replace(destination)

    return destination


def produce_video(
    config,
    prompt=None,
    from_stage=None,
    dry_run=False,
    story_file=None,
    keep_frames=False
):

    started = time.perf_counter()

    print("=" * 65)
    print("TOONFORGE-AI UNIFIED PRODUCTION SYSTEM")
    print("=" * 65)

    print("EPISODE:", config.episode_id)
    print("LANGUAGE:", config.language)
    print("MODEL:", config.model)
    print("RESOLUTION:", config.resolution)
    print("FPS:", config.fps)
    print("THREADS:", config.threads)
    print("PROMPT:", prompt or "Resume existing production")

    config.prepare()

    report_path = (
        config.reports / "production_report.json"
    )

    checkpoint = run_pipeline(
        config,
        prompt=prompt,
        from_stage=from_stage,
        dry_run=dry_run,
        story_file=story_file
    )

    if dry_run:

        print("TOONFORGE PRODUCTION DRY RUN SUCCESS")

        return None

    inspection = inspect_production(config)

    if inspection["status"] != "HEALTHY":
        raise RuntimeError("Production health check failed")

    final_video = finalize_episode(
        config,
        checkpoint
    )

    story = json.loads(
        config.story.read_text(
            encoding="utf-8-sig"
        )
    )

    cast = json.loads(
        config.cast.read_text(
            encoding="utf-8-sig"
        )
    )

    quality = json.loads(
        (config.reports / "quality_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    render = json.loads(
        (config.reports / "render_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    subtitle = json.loads(
        (config.reports / "subtitle_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    report = {
        "project": "ToonForge-AI",
        "version": "1.0",
        "episode": config.episode_id,
        "title": story["title"],
        "prompt": checkpoint.get("prompt"),
        "story_mode": checkpoint.get(
            "story_mode", "AUTOMATIC"
        ),
        "language": config.language,
        "environment": story["environment"],
        "characters": [
            {
                "speaker": character["speaker"],
                "character": character["character_id"]
            }
            for character in cast["characters"]
        ],
        "status": "COMPLETED",
        "summary": {
            "production_stages": len(STAGES),
            "completed_stages": sum(
                record["status"] == "COMPLETED"
                for record in checkpoint["stages"].values()
            ),
            "dialogues": len(story["dialogue"]),
            "characters": len(cast["characters"]),
            "frames": render["summary"]["encoded_frames"],
            "fps": config.fps,
            "resolution": list(config.resolution),
            "duration": render["summary"]["duration"],
            "subtitles": subtitle["summary"]["subtitles"],
            "quality_checks": quality["summary"]["total_checks"],
            "quality_passed": quality["summary"]["passed"],
            "quality_score": quality["summary"]["quality_score"],
            "file_size_mb": round(
                final_video.stat().st_size / (1024 * 1024),
                2
            ),
            "execution_time": round(
                time.perf_counter() - started,
                3
            ),
            "failed": 0
        },
        "final_video": str(final_video),
        "video_sha256": fingerprint(final_video)
    }

    temporary = report_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(report_path)

    if keep_frames:
        print("STORAGE CLEANUP: DISABLED BY USER")
    else:
        try:
            storage = cleanup_render_frames(
                config,
                dry_run=False
            )

            print(
                "STORAGE FILES DELETED:",
                storage["deleted_files"]
            )

            print(
                "STORAGE RECOVERED MB:",
                storage["recovered_mb"]
            )

        except Exception as error:
            print("STORAGE CLEANUP BLOCKED:", error)


    print("\n" + "=" * 65)
    print("TOONFORGE FINAL PRODUCTION SUMMARY")
    print("=" * 65)

    print("TITLE:", report["title"])
    print("ENVIRONMENT:", report["environment"])

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("STATUS:", report["status"])
    print("FINAL VIDEO:", final_video)
    print("REPORT:", report_path)

    print("=" * 65)
    print("TOONFORGE UNIFIED PRODUCTION SUCCESS")
    print("=" * 65)

    return report


def main():

    parser = argparse.ArgumentParser(
        description=(
            "ToonForge-AI automated animated video generator"
        )
    )

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument("--prompt")
    parser.add_argument("--story-file")

    parser.add_argument(
        "--voice-backend",
        choices=["piper", "indic-parler", "kokoro"],
        default="piper"
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--vertical",
        action="store_true",
        default=True
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=8
    )

    parser.add_argument(
        "--model",
        default="qwen2.5:7b"
    )

    parser.add_argument(
        "--from-stage",
        choices=STAGES
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    parser.add_argument(
        "--keep-frames",
        action="store_true",
        help="Preserve temporary rendering frames"
    )

    parser.add_argument(
        "--subtitle-style",
        choices=("classic", "karaoke", "speaker", "viral", "cinematic"),
        default="viral"
    )

    parser.add_argument(
        "--advanced-voice",
        default=None,
        help="Serialized advanced voice feature configuration"
    )

    args = parser.parse_args()

    import os

    os.environ.pop(
        "TOONFORGE_ADVANCED_VOICE_EXPLICIT",
        None
    )

    if args.advanced_voice is not None:

        os.environ["TOONFORGE_ADVANCED_VOICE_EXPLICIT"] = "1"


        import os

        try:
            settings = AdvancedVoiceConfig.deserialize(
                args.advanced_voice
            )

            environment = AdvancedVoiceConfig.production_environment(
                settings,
                language=args.language
            )

        except (ValueError, TypeError) as error:
            parser.error(str(error))

        for variable in AdvancedVoiceConfig.FEATURES.values():
            os.environ[variable] = environment[variable]

        print("=" * 60)
        print("ADVANCED VOICE CONFIGURATION")
        print("=" * 60)

        for feature, variable in AdvancedVoiceConfig.FEATURES.items():
            print(feature.upper(), ":", environment[variable] == "1")

        print("ADVANCED VOICE ROUTING: PASSED")


    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        vertical=args.vertical,
        threads=args.threads,
        model=args.model,
        voice_backend=args.voice_backend,
        subtitle_style=args.subtitle_style
    )

    produce_video(
        config,
        prompt=args.prompt,
        from_stage=args.from_stage,
        dry_run=args.dry_run,
        story_file=args.story_file,
        keep_frames=args.keep_frames
    )


if __name__ == "__main__":
    main()
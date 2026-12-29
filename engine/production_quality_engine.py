import json
import math
import time
import shutil
import argparse
import subprocess
import hashlib

from pathlib import Path

from production_config import ProductionConfig
from production_story_engine import validate_story


def run_quality_control(config):

    started = time.perf_counter()

    config.prepare()

    report_path = config.reports / "quality_report.json"

    report_path.unlink(missing_ok=True)

    checks = []

    def check(name, condition, stage):

        passed = bool(condition)

        checks.append({
            "name": name,
            "stage": stage,
            "passed": passed
        })

        print(
            "PASS:" if passed else "FAIL:",
            name
        )

        return passed

    def read_json(path):

        return json.loads(
            path.read_text(encoding="utf-8-sig")
        )

    def valid_file(path):

        return (
            path.is_file()
            and path.stat().st_size > 0
        )

    print("=" * 60)
    print("TOONFORGE PRODUCTION QUALITY CONTROL")
    print("=" * 60)

    print("EPISODE:", config.episode_id)

    # STAGE 1: Required production files

    print("\nSTAGE 1: FILE VALIDATION")

    required = {

        "story": config.story,

        "cast": config.cast,

        "audio_manifest":
            config.audio / "audio_manifest.json",

        "audio":
            config.audio / "conversation.wav",

        "timeline":
            config.audio / "timeline.json",

        "mouth_cues":
            config.audio / "mouth_cues.json",

        "animation":
            config.animation / "conversation.blend",

        "cinematic_animation":
            config.animation / "cinematic_conversation.blend",

        "animation_report":
            config.reports / "animation_report.json",

        "camera_report":
            config.reports / "camera_report.json",

        "environment_report":
            config.reports / "environment_report.json",

        "render_report":
            config.reports / "render_report.json",

        "subtitle_report":
            config.reports / "subtitle_report.json",

        "raw_video":
            config.renders / "raw_video.mp4",

        "subtitles":
            config.subtitles / "conversation.srt",

        "subtitled_video":
            config.renders / "subtitled_video.mp4"
    }

    for name, path in required.items():

        check(
            f"Required file: {name}",
            valid_file(path),
            "files"
        )

    # STAGE 2: Story and audio validation

    print("\nSTAGE 2: STORY AND AUDIO")

    try:

        story = read_json(config.story)

        validate_story(story, config.language)

        check("Story schema", True, "story")

        cast = read_json(config.cast)

        manifest = read_json(
            required["audio_manifest"]
        )

        timeline = read_json(
            required["timeline"]
        )

        cues = read_json(
            required["mouth_cues"]
        )["mouthCues"]

        from production_audio_validator import resolve_production_audio

        selected_audio = resolve_production_audio(config, manifest)

        if manifest.get("audio_mixing", False):

            check(
                "Mixed audio validation",
                selected_audio.name == "conversation_mixed.wav",
                "audio"
            )

            render_report = read_json(
                config.reports / "render_report.json"
            )

            check(
                "Renderer used mixed audio",
                render_report["summary"].get("audio_source")
                == selected_audio.name,
                "render"
            )

        frames = manifest["total_frames"]

        duration = manifest["duration"]

        lines = len(story["dialogue"])

        check(
            "Cast episode identity",
            cast["episode"] == config.episode_id,
            "cast"
        )

        check(
            "Cast title",
            cast["title"] == story["title"],
            "cast"
        )

        check(
            "Cast environment",
            cast["environment"] == story["environment"],
            "cast"
        )

        check(
            "Two unique actors",
            len(cast["characters"]) == 2
            and len({
                c["actor_id"]
                for c in cast["characters"]
            }) == 2,
            "cast"
        )

        check(
            "Audio sample rate",
            manifest["sample_rate"] == config.sample_rate,
            "audio"
        )

        check(
            "Audio FPS",
            manifest["fps"] == config.fps,
            "audio"
        )

        check(
            "Dialogue count consistency",
            len(timeline) == lines
            == manifest["total_lines"],
            "audio"
        )

        check(
            "Mouth cue count consistency",
            len(cues) == manifest["total_cues"]
            and len(cues) > 0,
            "audio"
        )

        check(
            "Audio duration consistency",
            math.isfinite(duration)
            and abs(duration - frames / config.fps) < 0.001,
            "audio"
        )

        check(
            "Dialogue content consistency",
            len(timeline) == lines
            and all(
                actual[key] == expected[key]
                for actual, expected in zip(
                    timeline, story["dialogue"]
                )
                for key in ("speaker", "text", "emotion")
            ),
            "audio"
        )

        previous_end = 0

        for index, line in enumerate(timeline):

            check(
                f"Dialogue timing {index + 1}",
                previous_end <= line["start"]
                < line["end"] <= duration,
                "audio"
            )

            previous_end = line["end"]

    except Exception as error:

        check(
            f"Story/audio validation: {error}",
            False,
            "story_audio"
        )

    # STAGE 3: Production report validation

    print("\nSTAGE 3: PRODUCTION REPORTS")

    reports = {}

    for stage in (
        "animation",
        "camera",
        "environment",
        "render",
        "subtitle"
    ):

        try:

            report = read_json(
                config.reports / f"{stage}_report.json"
            )

            reports[stage] = report

            check(
                f"{stage}: episode identity",
                report["episode"] == config.episode_id,
                stage
            )

            check(
                f"{stage}: zero failures",
                report["summary"]["failed"] == 0,
                stage
            )

        except Exception as error:

            check(
                f"{stage}: report error: {error}",
                False,
                stage
            )

    # STAGE 4: Cross-stage consistency

    print("\nSTAGE 4: CROSS-STAGE VALIDATION")

    try:

        animation = reports["animation"]["summary"]
        from camera_report_validator import validate_camera_report

        validate_camera_report(reports["camera"])

        camera = reports["camera"]["summary"]
        environment = reports["environment"]["summary"]
        render = reports["render"]["summary"]
        subtitle = reports["subtitle"]["summary"]

        from subtitle_report_validator import validate_subtitle_report

        try:
            subtitle_content_valid = validate_subtitle_report(
                story,
                reports["subtitle"],
                config.language
            )
        except (ValueError, KeyError, TypeError):
            subtitle_content_valid = False

        check(
            "Subtitle content consistency",
            subtitle_content_valid,
            "subtitle"
        )


        check(
            "Animation frame count",
            animation["frames"] == frames,
            "animation"
        )

        check(
            "Animation actor count",
            animation["actors"] == 2,
            "animation"
        )

        check(
            "Animation collision safety",
            animation["collision_frames"] == 0
            and (
                (
                    animation["actors"] == 1
                    and animation["minimum_safe_gap"] is None
                )
                or (
                    animation["minimum_safe_gap"] is not None
                    and animation["minimum_safe_gap"] >= 0.2499
                )
            ),
            "animation"
        )

        check(
            "Animation synchronization",
            animation["maximum_sync_error"] <= 0.0001,
            "animation"
        )

        check(
            "Animation audio track",
            animation["audio_tracks"] == 1,
            "animation"
        )

        check(
            "Camera count",
            camera["cameras"] == (
                {"V5": 13, "V4": 7}.get(
                    reports["camera"].get("camera_version"),
                    3
                )
            ),
            "camera"
        )

        check(
            "Camera frame verification",
            camera["frame_checks"] == frames,
            "camera"
        )

        check(
            "Camera marker consistency",
            camera["total_markers"]
            == (
                camera["total_shots"]
                if reports["camera"].get(
                    "camera_version"
                ) in ("V4", "V5")
                else camera["dialogue_cuts"] + 1
            ),
            "camera"
        )

        check(
            "Environment geometry",
            environment["environment_objects"] > 0,
            "environment"
        )

        check(
            "Environment lighting",
            environment["lights"] == 3,
            "environment"
        )

        check(
            "Environment animation preservation",
            environment["frames"] == frames,
            "environment"
        )

        check(
            "Environment camera preservation",
            environment["camera_markers"]
            == camera["total_markers"],
            "environment"
        )

        check(
            "Environment scene file",
            valid_file(
                config.scenes /
                f"{story['environment']}.blend"
            ),
            "environment"
        )

        check(
            "Rendered frame consistency",
            render["rendered_frames"]
            == render["encoded_frames"]
            == frames,
            "render"
        )

        check(
            "Subtitle count consistency",
            subtitle["subtitles"] == lines,
            "subtitle"
        )

        check(
            "Subtitle overlap validation",
            subtitle["overlapping_subtitles"] == 0,
            "subtitle"
        )

        check(
            "Subtitle video frame consistency",
            subtitle["frames"] == frames,
            "subtitle"
        )

        for name in (
            "camera",
            "environment",
            "render",
            "subtitle"
        ):

            check(
                f"{name}: resolution consistency",
                reports[name]["summary"]["resolution"]
                == list(config.resolution),
                name
            )

    except Exception as error:

        check(
            f"Cross-stage validation: {error}",
            False,
            "cross_stage"
        )

    # STAGE 5: Independent video verification

    print("\nSTAGE 5: FINAL VIDEO VALIDATION")

    source = required["subtitled_video"]

    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")

    try:

        if not ffprobe or not ffmpeg:
            raise RuntimeError("FFmpeg tools missing")

        result = subprocess.run(
            [
                ffprobe,
                "-v", "error",
                "-count_frames",
                "-show_streams",
                "-show_format",
                "-of", "json",
                str(source)
            ],
            capture_output=True,
            text=True,
            check=True
        )

        metadata = json.loads(result.stdout)

        videos = [
            stream for stream in metadata["streams"]
            if stream["codec_type"] == "video"
        ]

        audios = [
            stream for stream in metadata["streams"]
            if stream["codec_type"] == "audio"
        ]

        if len(videos) != 1 or len(audios) != 1:
            raise RuntimeError("Invalid stream count")

        video = videos[0]
        audio = audios[0]

        check(
            "Final video stream count",
            len(videos) == 1,
            "video"
        )

        check(
            "Final audio stream count",
            len(audios) == 1,
            "video"
        )

        check(
            "Final video codec",
            video["codec_name"] == "h264",
            "video"
        )

        check(
            "Final audio codec",
            audio["codec_name"] == "aac",
            "video"
        )

        check(
            "Final pixel format",
            video["pix_fmt"] == "yuv420p",
            "video"
        )

        check(
            "Final video resolution",
            (
                video["width"],
                video["height"]
            ) == config.resolution,
            "video"
        )

        check(
            "Final video frames",
            int(video["nb_read_frames"]) == frames,
            "video"
        )

        numerator, denominator = map(
            int,
            video["avg_frame_rate"].split("/")
        )

        check(
            "Final video FPS",
            abs(
                numerator / denominator - config.fps
            ) < 0.001,
            "video"
        )

        check(
            "Final video duration",
            abs(
                float(metadata["format"]["duration"])
                - duration
            ) < 0.1,
            "video"
        )

        check(
            "Final audio duration",
            abs(
                float(audio["duration"]) - duration
            ) < 0.1,
            "video"
        )

        subprocess.run(
            [
                ffmpeg,
                "-v", "error",
                "-xerror",
                "-i", str(source),
                "-f", "null",
                "-"
            ],
            check=True
        )

        check(
            "Complete video and audio decoding",
            True,
            "video"
        )

    except Exception as error:

        check(
            f"Final video validation: {error}",
            False,
            "video"
        )

    # STAGE 6: Quality summary

    failed_checks = [
        item for item in checks
        if not item["passed"]
    ]

    passed = len(checks) - len(failed_checks)

    failed = len(failed_checks)

    status = "PASSED" if failed == 0 else "FAILED"

    fingerprint = None

    if failed == 0:

        digest = hashlib.sha256()

        with source.open("rb") as file:

            for chunk in iter(
                lambda: file.read(1024 * 1024),
                b""
            ):

                digest.update(chunk)

        fingerprint = digest.hexdigest()

    report = {
        "episode": config.episode_id,
        "status": status,
        "summary": {
            "total_checks": len(checks),
            "passed": passed,
            "failed": failed,
            "quality_score": round(
                passed / len(checks) * 100,
                2
            ),
            "execution_time": round(
                time.perf_counter() - started,
                3
            )
        },
        "checks": checks,
        "failed_checks": failed_checks,
        "video": str(source),
        "video_sha256": fingerprint
    }

    temporary = report_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(report_path)

    print("\n" + "=" * 60)
    print("PRODUCTION QUALITY CONTROL SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("STATUS:", status)
    print("REPORT:", report_path)

    if failed:

        print("\nFAILED CHECKS:")

        for item in failed_checks:

            print(
                item["stage"],
                ":",
                item["name"]
            )

        raise RuntimeError(
            "Production quality control failed"
        )

    print("TOONFORGE PRODUCTION QUALITY SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language
    )

    run_quality_control(config)


if __name__ == "__main__":
    main()

import json
import argparse
import hashlib
import time

from production_config import ProductionConfig
from production_story_engine import validate_story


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


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def fingerprint(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


def require(condition, message):

    if not condition:
        raise RuntimeError(message)


def verify_file(path):

    require(
        path.is_file(),
        f"Missing file: {path.name}"
    )

    require(
        path.stat().st_size > 0,
        f"Empty file: {path.name}"
    )


def verify_report(config, stage):

    path = config.reports / f"{stage}_report.json"

    verify_file(path)

    report = read_json(path)

    require(
        report["episode"] == config.episode_id,
        "Episode identity mismatch"
    )

    require(
        report["summary"]["failed"] == 0,
        "Stage contains failed checks"
    )

    return report


def verify_stage(config, stage):

    if stage == "story":

        verify_file(config.story)

        validate_story(
            read_json(config.story),
            config.language
        )

        return

    story = read_json(config.story)

    if stage == "audio":

        for name in (
            "audio_manifest.json",
            "conversation.wav",
            "timeline.json",
            "mouth_cues.json"
        ):

            verify_file(config.audio / name)

        manifest = read_json(
            config.audio / "audio_manifest.json"
        )

        from production_audio_validator import resolve_production_audio

        requested_backend = manifest.get(
            "requested_voice_backend", "piper"
        )

        require(
            requested_backend == config.voice_backend,
            "Requested voice backend mismatch"
        )

        actual_backend = manifest.get(
            "voice_backend", "piper"
        )

        require(
            actual_backend == requested_backend
            or (
                requested_backend == "indic-parler"
                and actual_backend == "piper"
                and manifest.get("fallback_used") is True
            ),
            "Invalid actual voice backend"
        )

        resolve_production_audio(config, manifest)

        timeline = read_json(
            config.audio / "timeline.json"
        )

        cues = read_json(
            config.audio / "mouth_cues.json"
        )["mouthCues"]

        require(
            manifest["fps"] == config.fps,
            "Audio FPS mismatch"
        )

        require(
            manifest["sample_rate"] == config.sample_rate,
            "Audio sample rate mismatch"
        )

        require(
            len(timeline)
            == manifest["total_lines"]
            == len(story["dialogue"]),
            "Dialogue count mismatch"
        )

        require(
            len(cues) == manifest["total_cues"] > 0,
            "Mouth cue count mismatch"
        )

        for actual, expected in zip(
            timeline,
            story["dialogue"]
        ):

            for key in ("speaker", "text", "emotion"):

                require(
                    actual[key] == expected[key],
                    f"Audio dialogue mismatch: {key}"
                )

        return

    if stage == "cast":

        verify_file(config.cast)

        cast = read_json(config.cast)

        require(
            cast["episode"] == config.episode_id,
            "Cast episode mismatch"
        )

        require(
            cast["title"] == story["title"],
            "Cast title mismatch"
        )

        require(
            cast["environment"] == story["environment"],
            "Cast environment mismatch"
        )

        require(
            len(cast["characters"]) == 2,
            "Invalid character count"
        )

        require(
            {
                character["actor_id"]
                for character in cast["characters"]
            } == {"A", "B"},
            "Invalid actor identities"
        )

        return

    report = verify_report(config, stage)

    summary = report["summary"]

    manifest = read_json(
        config.audio / "audio_manifest.json"
    )

    frames = manifest["total_frames"]

    if stage == "animation":

        verify_file(
            config.animation / "conversation.blend"
        )

        require(
            summary["frames"] == frames,
            "Animation frame mismatch"
        )

        require(
            summary["collision_frames"] == 0,
            "Character collision detected"
        )

        require(
            summary["maximum_sync_error"] <= 0.0001,
            "Animation synchronization failure"
        )

    elif stage == "camera":

        verify_file(
            config.animation /
            "cinematic_conversation.blend"
        )

        require(
            summary["frame_checks"] == frames,
            "Camera frame mismatch"
        )

        from camera_report_validator import validate_camera_report

        camera_report = read_json(
            config.reports / "camera_report.json"
        )

        validate_camera_report(camera_report)

        require(
            summary["cameras"] == (
                {"V5": 13, "V4": 7}.get(
                    camera_report.get("camera_version"),
                    3
                )
            ),
            "Camera count mismatch"
        )

    elif stage == "environment":

        verify_file(
            config.scenes /
            f"{story['environment']}.blend"
        )

        require(
            summary["frames"] == frames,
            "Environment frame mismatch"
        )

        require(
            summary["environment_objects"] > 0,
            "Missing environment geometry"
        )

    elif stage == "render":

        verify_file(
            config.renders / "raw_video.mp4"
        )

        require(
            summary["encoded_frames"] == frames,
            "Rendered frame mismatch"
        )

    elif stage == "subtitle":

        from subtitle_report_validator import validate_subtitle_report

        try:
            subtitle_valid = validate_subtitle_report(
                story,
                report,
                config.language
            )
        except (ValueError, KeyError, TypeError):
            subtitle_valid = False

        require(
            subtitle_valid,
            "Subtitle content mismatch"
        )


        verify_file(
            config.subtitles / "conversation.srt"
        )

        verify_file(
            config.renders / "subtitled_video.mp4"
        )

        require(
            summary["subtitles"]
            == len(story["dialogue"]),
            "Subtitle count mismatch"
        )

        require(
            summary["frames"] == frames,
            "Subtitle frame mismatch"
        )

    elif stage == "quality":

        require(
            report["status"] == "PASSED",
            "Quality control failed"
        )

        video = (
            config.renders / "subtitled_video.mp4"
        )

        verify_file(video)

        require(
            fingerprint(video) == report["video_sha256"],
            "Video fingerprint mismatch"
        )

    if stage in (
        "camera",
        "environment",
        "render",
        "subtitle"
    ):

        require(
            summary["resolution"]
            == list(config.resolution),
            "Resolution mismatch"
        )


def inspect_production(config, simulate_failure=None):

    started = time.perf_counter()

    config.prepare()

    results = []

    recovery_stage = None

    print("=" * 60)
    print("TOONFORGE PRODUCTION RECOVERY ENGINE")
    print("=" * 60)

    print("EPISODE:", config.episode_id)

    if simulate_failure:

        print("MODE: FAILURE SIMULATION")
        print("SIMULATED STAGE:", simulate_failure)

    else:

        print("MODE: PRODUCTION INSPECTION")

    for stage in STAGES:

        if recovery_stage is not None:

            results.append({
                "stage": stage,
                "status": "BLOCKED",
                "reason": (
                    f"Depends on recovery of {recovery_stage}"
                )
            })

            print("BLOCKED:", stage)

            continue

        try:

            if stage == simulate_failure:

                raise RuntimeError(
                    "Simulated production failure"
                )

            verify_stage(config, stage)

            results.append({
                "stage": stage,
                "status": "PASSED",
                "reason": None
            })

            print("PASSED:", stage)

        except Exception as error:

            recovery_stage = stage

            results.append({
                "stage": stage,
                "status": "FAILED",
                "reason": str(error)
            })

            print("FAILED:", stage)
            print("REASON:", error)

    if recovery_stage is None:

        recovery_plan = []

    else:

        index = STAGES.index(recovery_stage)

        recovery_plan = list(STAGES[index:])

    passed = sum(
        item["status"] == "PASSED"
        for item in results
    )

    failed = sum(
        item["status"] == "FAILED"
        for item in results
    )

    blocked = sum(
        item["status"] == "BLOCKED"
        for item in results
    )

    report = {
        "episode": config.episode_id,
        "simulation": simulate_failure,
        "status": (
            "HEALTHY"
            if recovery_stage is None
            else "RECOVERY_REQUIRED"
        ),
        "summary": {
            "total_stages": len(STAGES),
            "passed": passed,
            "failed": failed,
            "blocked": blocked,
            "recovery_steps": len(recovery_plan),
            "execution_time": round(
                time.perf_counter() - started,
                3
            )
        },
        "stages": results,
        "recovery_stage": recovery_stage,
        "recovery_plan": recovery_plan
    }

    if simulate_failure:

        destination = (
            config.reports /
            f"recovery_simulation_{simulate_failure}.json"
        )

    else:

        destination = (
            config.reports / "recovery_report.json"
        )

    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(destination)

    print("\n" + "=" * 60)
    print("PRODUCTION RECOVERY SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("STATUS:", report["status"])
    print("RECOVERY STAGE:", recovery_stage)

    if recovery_plan:

        print("\nRECOVERY PLAN:")

        for index, stage in enumerate(
            recovery_plan, start=1
        ):

            print(f"{index}. {stage}")

    print("REPORT:", destination)

    print("TOONFORGE RECOVERY INSPECTION SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--simulate-failure",
        choices=STAGES
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--voice-backend",
        choices=["piper", "indic-parler", "kokoro"],
        default="piper"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        voice_backend=args.voice_backend,
        language=args.language
    )

    report = inspect_production(
        config,
        simulate_failure=args.simulate_failure
    )

    if (
        not args.simulate_failure
        and report["status"] != "HEALTHY"
    ):

        raise SystemExit(1)


if __name__ == "__main__":
    main()

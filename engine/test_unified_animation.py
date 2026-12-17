import bpy
import sys
import json
import time
import argparse
import traceback

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import build_face

from universal_lipsync_engine import build_mouth

from dialogue_sync_engine import (
    load_audio_data,
    attach_audio
)

from unified_animation_engine import animate_unified

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/unified_animation"


def test_character(path, speaker, audio_data):

    manifest, timeline, cues, audio_path = audio_data

    started = time.perf_counter()

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    statistics = animate_unified(
        scene,
        rig,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker
    )

    attach_audio(
        scene,
        audio_path,
        manifest["total_frames"]
    )

    total = manifest["total_frames"]

    assert statistics["head_keyframes"] == total

    assert statistics["gesture_keyframes"] == total * 6

    assert statistics["playback_checks"] == total * 7

    assert statistics["facial_preservation_checks"] == total * 5

    assert statistics["speaker_frames"] > 0

    assert statistics["listener_frames"] > 0

    assert (
        statistics["speaker_frames"]
        + statistics["listener_frames"]
        + statistics["idle_frames"]
    ) == total

    print("CHARACTER:", path.stem)

    print("SPEAKER:", speaker)

    print("COMBINED COMPATIBILITY: PASSED")

    return {
        "character": path.stem,
        "speaker": speaker,
        "status": "passed",
        "seconds": round(
            time.perf_counter() - started, 3
        ),
        **statistics
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--character",
        default="gamer_01"
    )

    parser.add_argument(
        "--all",
        action="store_true"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    started = time.perf_counter()

    audio_data = load_audio_data("test")

    paths = sorted(ASSETS.glob("*.blend"))

    if not args.all:

        paths = [
            path for path in paths
            if path.stem == args.character
        ]

    if not paths:

        raise RuntimeError(
            "No character templates found"
        )

    results = []

    for path in paths:

        for speaker in ("A", "B"):

            print("\n" + "=" * 60)

            print("TESTING:", path.stem, speaker)

            try:

                result = test_character(
                    path,
                    speaker,
                    audio_data
                )

            except Exception as error:

                traceback.print_exc()

                result = {
                    "character": path.stem,
                    "speaker": speaker,
                    "status": "failed",
                    "error": str(error)
                }

            results.append(result)

    passed = [
        r for r in results
        if r["status"] == "passed"
    ]

    failed = len(results) - len(passed)

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = (
        "full_compatibility_report.json"
        if args.all
        else f"{args.character}_report.json"
    )

    report = OUTPUT / filename

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("TOONFORGE UNIFIED COMPATIBILITY SUMMARY")

    print("=" * 60)

    print("CHARACTERS:", len(paths))

    print("TOTAL TESTS:", len(results))

    print("PASSED:", len(passed))

    print("FAILED:", failed)

    for key in (
        "frames",
        "head_keyframes",
        "gesture_keyframes",
        "facial_preservation_checks",
        "playback_checks"
    ):

        print(
            key.upper(),
            sum(r.get(key, 0) for r in passed)
        )

    print(
        "EXECUTION TIME:",
        round(time.perf_counter() - started, 3)
    )

    print("REPORT:", report)

    if failed:

        raise RuntimeError(
            "Unified compatibility failed"
        )

    print("TOONFORGE UNIFIED COMPATIBILITY SUCCESS")


if __name__ == "__main__":

    main()

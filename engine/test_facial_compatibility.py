
import bpy
import sys
import json
import time
import traceback

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from universal_facial_engine import build_face
from universal_lipsync_engine import build_mouth

from dialogue_sync_engine import (
    load_audio_data,
    animate_dialogue,
    attach_audio
)

from facial_integration_engine import (
    animate_face,
    verify_combined
)

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/facial_compatibility"

CONFIG = ROOT / "config/characters"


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

    animate_dialogue(
        scene,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker
    )

    statistics = animate_face(
        scene,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker
    )

    verify_combined(
        scene,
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

    if statistics["speaker_frames"] <= 0:
        raise RuntimeError("No speaking frames")

    if statistics["listener_frames"] <= 0:
        raise RuntimeError("No listener reactions")

    if statistics["blink_frames"] <= 0:
        raise RuntimeError("No blinking detected")

    total = manifest["total_frames"]

    counted = (
        statistics["speaker_frames"]
        + statistics["listener_frames"]
        + statistics["idle_frames"]
    )

    if counted != total:
        raise RuntimeError("Facial frame count mismatch")

    elapsed = time.perf_counter() - started

    print("CHARACTER:", path.stem)
    print("SPEAKER:", speaker)
    print("COMPATIBILITY: PASSED")

    return {
        "character": path.stem,
        "speaker": speaker,
        "status": "passed",
        "frames": total,
        "mouth_checks": total,
        "eye_checks": total * 2,
        "brow_checks": total * 2,
        "statistics": statistics,
        "seconds": round(elapsed, 3)
    }


def main():

    started = time.perf_counter()

    audio_data = load_audio_data("test")

    characters = []

    for config_path in sorted(CONFIG.glob("*.json")):

        config = json.loads(
            config_path.read_text(
                encoding="utf-8-sig"
            )
        )

        characters.append(config["id"])

    if not characters:
        raise RuntimeError("No character templates found")

    if len(characters) != len(set(characters)):
        raise RuntimeError("Duplicate character IDs")

    results = []

    for character in characters:

        path = ASSETS / f"{character}.blend"

        for speaker in ["A", "B"]:

            print("\n" + "=" * 60)
            print("TESTING:", character)
            print("SPEAKER:", speaker)
            print("=" * 60)

            try:

                if not path.is_file():
                    raise FileNotFoundError(path)

                result = test_character(
                    path,
                    speaker,
                    audio_data
                )

                results.append(result)

            except Exception as error:

                traceback.print_exc()

                results.append({
                    "character": character,
                    "speaker": speaker,
                    "status": "failed",
                    "error": str(error)
                })

                print("COMPATIBILITY: FAILED")

    passed = [
        item for item in results
        if item["status"] == "passed"
    ]

    failed = [
        item for item in results
        if item["status"] == "failed"
    ]

    verified_characters = sum(
        all(
            any(
                item["character"] == character
                and item["speaker"] == speaker
                and item["status"] == "passed"
                for item in results
            )
            for speaker in ["A", "B"]
        )
        for character in characters
    )

    report = {
        "project": "ToonForge AI",
        "test": "Universal facial compatibility",
        "total_characters": len(characters),
        "verified_characters": verified_characters,
        "total_tests": len(results),
        "passed": len(passed),
        "failed": len(failed),
        "total_frames": sum(
            item["frames"] for item in passed
        ),
        "mouth_checks": sum(
            item["mouth_checks"] for item in passed
        ),
        "eye_checks": sum(
            item["eye_checks"] for item in passed
        ),
        "brow_checks": sum(
            item["brow_checks"] for item in passed
        ),
        "execution_seconds": round(
            time.perf_counter() - started, 3
        ),
        "results": results
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = OUTPUT / "compatibility_report.json"

    destination.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TOONFORGE FACIAL COMPATIBILITY SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(characters))
    print("VERIFIED CHARACTERS:", verified_characters)
    print("TOTAL TESTS:", len(results))
    print("PASSED:", len(passed))
    print("FAILED:", len(failed))

    print("TOTAL FRAMES:", report["total_frames"])
    print("MOUTH CHECKS:", report["mouth_checks"])
    print("EYE CHECKS:", report["eye_checks"])
    print("BROW CHECKS:", report["brow_checks"])

    print("EXECUTION TIME:", report["execution_seconds"])
    print("REPORT:", destination)

    if failed:
        raise RuntimeError(
            f"{len(failed)} compatibility tests failed"
        )

    print("TOONFORGE UNIVERSAL FACIAL SUCCESS")


if __name__ == "__main__":

    main()

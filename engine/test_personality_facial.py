import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    NEUTRAL,
    EMOTIONS,
    blink_at
)

from universal_lipsync_engine import (
    build_mouth,
    apply_mouth
)

from personality_facial_engine import (
    PersonalityFacialEngine
)

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/personality_animation"

FPS = 30

FRAMES = 120

TOLERANCE = 0.0001


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def test_character(path, profile):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    engine = PersonalityFacialEngine(
        face,
        profile
    )

    results = []

    for emotion, config in EMOTIONS.items():

        eye_checks = 0

        brow_checks = 0

        mouth_checks = 0

        head_checks = 0

        blink_frames = 0

        maximum_error = 0.0

        try:

            for frame in range(FRAMES):

                t = frame / FPS

                # Simulate changing mouth shapes independently.

                width = 1.0 + 0.2 * math.sin(t * 5)

                opening = 0.7 + 0.4 * math.sin(t * 8)

                apply_mouth(
                    mouth_rig,
                    width=width,
                    opening=opening
                )

                mouth_before = (
                    mouth_rig["mouth"].matrix_world.copy()
                )

                mouth_scale = tuple(
                    mouth_rig["controller"].scale
                )

                head_before = (
                    rig["head"].matrix_world.copy()
                )

                engine.apply(emotion, t)

                expected = tuple(
                    base + (target - base)
                    * profile.facial_intensity
                    for base, target in zip(
                        NEUTRAL,
                        config
                    )
                )

                blink = blink_at(t)

                if blink < 0.99:

                    blink_frames += 1

                expected_eye = max(
                    0.05,
                    expected[0] * blink
                )

                for index, side in enumerate(
                    ["Left", "Right"]
                ):

                    eye = face["eyes"][side]["controller"]

                    brow_data = face["brows"][side]

                    brow = brow_data["controller"]

                    eye_error = abs(
                        eye.scale.z - expected_eye
                    )

                    rotation_error = abs(
                        brow.rotation_euler.y
                        - math.radians(expected[index + 1])
                    )

                    expected_lift = (
                        brow_data["location"].z
                        + expected[index + 3]
                        * face["lift_scale"]
                    )

                    lift_error = abs(
                        brow.location.z - expected_lift
                    )

                    errors = (
                        eye_error,
                        rotation_error,
                        lift_error
                    )

                    if not all(
                        math.isfinite(v) for v in errors
                    ):

                        raise RuntimeError(
                            "Non-finite facial transform"
                        )

                    maximum_error = max(
                        maximum_error,
                        *errors
                    )

                    if max(errors) > TOLERANCE:

                        raise RuntimeError(
                            f"Facial scaling failed: {side}"
                        )

                    eye_checks += 1

                    brow_checks += 2

                mouth_error = matrix_error(
                    mouth_before,
                    mouth_rig["mouth"].matrix_world
                )

                if mouth_error > TOLERANCE:

                    raise RuntimeError(
                        "Mouth geometry interference"
                    )

                if tuple(
                    mouth_rig["controller"].scale
                ) != mouth_scale:

                    raise RuntimeError(
                        "Lip-sync controller interference"
                    )

                mouth_checks += 1

                head_error = matrix_error(
                    head_before,
                    rig["head"].matrix_world
                )

                if head_error > TOLERANCE:

                    raise RuntimeError(
                        "Head controller interference"
                    )

                head_checks += 1

            # Verify zero expression strength.

            neutral = engine.scale_expression(
                config,
                strength=0.0
            )

            if tuple(neutral) != tuple(NEUTRAL):

                raise RuntimeError(
                    "Neutral expression reset failed"
                )

            if blink_frames == 0:

                raise RuntimeError(
                    "Blink animation missing"
                )

            result = {
                "character": path.stem,
                "personality": profile.type,
                "emotion": emotion,
                "frames": FRAMES,
                "eye_checks": eye_checks,
                "brow_checks": brow_checks,
                "mouth_checks": mouth_checks,
                "head_checks": head_checks,
                "blink_frames": blink_frames,
                "maximum_error": maximum_error,
                "status": "passed"
            }

        except Exception as error:

            result = {
                "character": path.stem,
                "emotion": emotion,
                "status": "failed",
                "error": str(error)
            }

        finally:

            engine.reset()

            apply_mouth(
                mouth_rig,
                width=1.0,
                opening=1.0
            )

        results.append(result)

        print(
            path.stem,
            "|",
            emotion,
            "|",
            result["status"].upper()
        )

        if result["status"] == "failed":

            print("ERROR:", result["error"])

    return results


def main():

    started = time.perf_counter()

    profiles = load_all_profiles()

    paths = sorted(ASSETS.glob("*.blend"))

    if not paths:

        raise RuntimeError(
            "No character templates found"
        )

    if {p.stem for p in paths} != set(profiles):

        raise RuntimeError(
            "Template and profile IDs do not match"
        )

    results = []

    for path in paths:

        profile = profiles[path.stem]

        print("\n" + "=" * 60)

        print("CHARACTER:", path.stem)

        print("PERSONALITY:", profile.type)

        print(
            "FACIAL INTENSITY:",
            profile.facial_intensity
        )

        results.extend(
            test_character(path, profile)
        )

    passed = [
        r for r in results
        if r["status"] == "passed"
    ]

    failed = len(results) - len(passed)

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    report = OUTPUT / "facial_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("PERSONALITY FACIAL SUMMARY")

    print("=" * 60)

    print("CHARACTERS:", len(paths))

    print("EMOTIONS:", len(EMOTIONS))

    print("TOTAL TESTS:", len(results))

    print("PASSED:", len(passed))

    print("FAILED:", failed)

    for key in (
        "frames",
        "eye_checks",
        "brow_checks",
        "mouth_checks",
        "head_checks",
        "blink_frames"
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
            "Personality facial compatibility failed"
        )

    print(
        "TOONFORGE PERSONALITY FACIAL SUCCESS"
    )


if __name__ == "__main__":

    main()

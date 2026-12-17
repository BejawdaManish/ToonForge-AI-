import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from personality_head_motion_engine import (
    PersonalityHeadMotion
)

from universal_head_motion_engine import (
    resolve_head_controller,
    matrix_error
)

from universal_head_motion_library import (
    MOTIONS,
    evaluate_motion
)

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/personality_animation"

MOTION_NAMES = [
    name for name in MOTIONS
    if name != "neutral"
]

FPS = 30

FRAMES = 60

TOLERANCE = 0.0001

LIMITS = (20.0, 20.0, 25.0)


def test_character(path, profile):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig, components = resolve_head_controller(scene)

    engine = PersonalityHeadMotion(
        rig,
        profile
    )

    head = rig["head"]

    engine.reset()

    bpy.context.view_layer.update()

    head_inverse = head.matrix_world.inverted()

    facial_rest = {
        obj.name:
            head_inverse @ obj.matrix_world
        for obj in components
    }

    body_objects = [
        obj for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
        and obj not in components
    ]

    body_rest = {
        obj.name: obj.matrix_world.copy()
        for obj in body_objects
    }

    results = []

    for motion in MOTION_NAMES:

        rotation_checks = 0

        facial_checks = 0

        body_checks = 0

        maximum_error = 0.0

        maximum_rotation = 0.0

        try:

            for frame in range(FRAMES):

                t = frame / FPS

                rotation = evaluate_motion(
                    motion,
                    t * profile.motion_speed
                )

                expected = tuple(
                    math.radians(
                        max(
                            -limit,
                            min(
                                limit,
                                value *
                                profile.head_motion_intensity
                            )
                        )
                    )
                    for value, limit in zip(
                        rotation,
                        LIMITS
                    )
                )

                actual = engine.apply(
                    motion,
                    t
                )

                for a, b in zip(actual, expected):

                    if not math.isfinite(a):

                        raise RuntimeError(
                            "Invalid rotation"
                        )

                    error = abs(a - b)

                    maximum_error = max(
                        maximum_error,
                        error
                    )

                    if error > TOLERANCE:

                        raise RuntimeError(
                            "Personality scaling mismatch"
                        )

                    rotation_checks += 1

                maximum_rotation = max(
                    maximum_rotation,
                    *[abs(v) for v in actual]
                )

                bpy.context.view_layer.update()

                inverse = head.matrix_world.inverted()

                for obj in components:

                    relative = (
                        inverse @ obj.matrix_world
                    )

                    error = matrix_error(
                        relative,
                        facial_rest[obj.name]
                    )

                    if error > TOLERANCE:

                        raise RuntimeError(
                            f"Facial interference: {obj.name}"
                        )

                    facial_checks += 1

                for obj in body_objects:

                    error = matrix_error(
                        obj.matrix_world,
                        body_rest[obj.name]
                    )

                    if error > TOLERANCE:

                        raise RuntimeError(
                            f"Body interference: {obj.name}"
                        )

                    body_checks += 1

            if maximum_rotation <= TOLERANCE:

                raise RuntimeError(
                    "No head movement detected"
                )

            engine.apply(
                motion,
                0.5,
                strength=0.0
            )

            if any(
                abs(v) > TOLERANCE
                for v in head.rotation_euler
            ):

                raise RuntimeError(
                    "Zero-strength reset failed"
                )

            result = {
                "character": path.stem,
                "personality": profile.type,
                "motion": motion,
                "frames": FRAMES,
                "rotation_checks": rotation_checks,
                "facial_checks": facial_checks,
                "body_checks": body_checks,
                "maximum_error": maximum_error,
                "maximum_rotation": maximum_rotation,
                "status": "passed"
            }

        except Exception as error:

            result = {
                "character": path.stem,
                "motion": motion,
                "status": "failed",
                "error": str(error)
            }

        finally:

            engine.reset()

            bpy.context.view_layer.update()

        results.append(result)

        print(
            path.stem,
            "|",
            motion,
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
            "HEAD INTENSITY:",
            profile.head_motion_intensity
        )

        print(
            "MOTION SPEED:",
            profile.motion_speed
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

    report = OUTPUT / "head_motion_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("PERSONALITY HEAD MOTION SUMMARY")

    print("=" * 60)

    print("CHARACTERS:", len(paths))

    print("MOTION TYPES:", len(MOTION_NAMES))

    print("TOTAL TESTS:", len(results))

    print("PASSED:", len(passed))

    print("FAILED:", failed)

    for key in (
        "frames",
        "rotation_checks",
        "facial_checks",
        "body_checks"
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
            "Personality head motion failed"
        )

    print(
        "TOONFORGE PERSONALITY HEAD MOTION SUCCESS"
    )


if __name__ == "__main__":

    main()

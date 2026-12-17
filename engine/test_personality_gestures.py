import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import (
    resolve_controllers,
    measure_proportions
)

from personality_engine import load_all_profiles

from personality_gesture_engine import (
    PersonalityGestureEngine
)

from universal_gesture_library import (
    UniversalGestureLibrary
)

GESTURES = [
    "talking",
    "angry",
    "confused",
    "happy",
    "surprised",
    "sad",
    "idle",
    "listen_neutral",
    "listen_confused",
    "listen_defensive",
    "listen_happy",
    "listen_surprised",
    "listen_sad"
]

FPS = 30

FRAMES = 60

TOLERANCE = 0.0001

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/personality_animation"


def test_character(path, profile):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = resolve_controllers(scene)

    proportions = measure_proportions(rig)

    engine = PersonalityGestureEngine(
        rig,
        proportions,
        profile
    )

    reference = UniversalGestureLibrary(
        rig,
        proportions
    )

    controls = engine.controls

    head_before = tuple(
        rig["head"].rotation_euler
    )

    root_before = tuple(
        rig["root"].rotation_euler
    )

    results = []

    for gesture in GESTURES:

        checks = 0

        maximum_error = 0.0

        maximum_rotation = 0.0

        try:

            for frame in range(FRAMES):

                t = frame / FPS

                reference.apply(
                    gesture,
                    t * profile.motion_speed,
                    strength=1.0,
                    adaptive=True
                )

                expected = {
                    obj.name: tuple(
                        v * profile.gesture_intensity
                        for v in obj.rotation_euler
                    )
                    for obj in controls
                }

                engine.apply(
                    gesture,
                    t,
                    strength=1.0
                )

                for obj in controls:

                    actual = tuple(
                        obj.rotation_euler
                    )

                    if not all(
                        math.isfinite(v)
                        for v in actual
                    ):

                        raise RuntimeError(
                            "Non-finite rotation"
                        )

                    error = max(
                        abs(a - b)
                        for a, b in zip(
                            actual,
                            expected[obj.name]
                        )
                    )

                    maximum_error = max(
                        maximum_error,
                        error
                    )

                    maximum_rotation = max(
                        maximum_rotation,
                        *[abs(v) for v in actual]
                    )

                    if error > TOLERANCE:

                        raise RuntimeError(
                            f"Scaling mismatch: {obj.name}"
                        )

                    checks += 1

                if tuple(
                    rig["head"].rotation_euler
                ) != head_before:

                    raise RuntimeError(
                        "Head interference"
                    )

                if tuple(
                    rig["root"].rotation_euler
                ) != root_before:

                    raise RuntimeError(
                        "Root interference"
                    )

            if maximum_rotation <= TOLERANCE:

                raise RuntimeError(
                    "No gesture movement detected"
                )

            # Zero strength must restore neutral pose.

            engine.apply(
                gesture,
                0.5,
                strength=0.0
            )

            for obj in controls:

                if any(
                    abs(v) > TOLERANCE
                    for v in obj.rotation_euler
                ):

                    raise RuntimeError(
                        "Zero-strength reset failed"
                    )

            result = {
                "character": path.stem,
                "personality": profile.type,
                "gesture": gesture,
                "frames": FRAMES,
                "rotation_checks": checks,
                "maximum_error": maximum_error,
                "maximum_rotation": maximum_rotation,
                "status": "passed"
            }

        except Exception as error:

            result = {
                "character": path.stem,
                "gesture": gesture,
                "status": "failed",
                "error": str(error)
            }

        finally:

            engine.reset()

        results.append(result)

        print(
            path.stem,
            "|",
            gesture,
            "|",
            result["status"].upper()
        )

    return results


def main():

    started = time.perf_counter()

    profiles = load_all_profiles()

    paths = sorted(
        ASSETS.glob("*.blend")
    )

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
            "GESTURE INTENSITY:",
            profile.gesture_intensity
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

    report = OUTPUT / "gesture_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("PERSONALITY GESTURE SUMMARY")

    print("=" * 60)

    print("CHARACTERS:", len(paths))

    print("GESTURE TYPES:", len(GESTURES))

    print("TOTAL TESTS:", len(results))

    print("PASSED:", len(passed))

    print("FAILED:", failed)

    print(
        "FRAMES:",
        sum(r["frames"] for r in passed)
    )

    print(
        "ROTATION CHECKS:",
        sum(r["rotation_checks"] for r in passed)
    )

    print(
        "EXECUTION TIME:",
        round(time.perf_counter() - started, 3)
    )

    print("REPORT:", report)

    if failed:

        raise RuntimeError(
            "Personality gesture compatibility failed"
        )

    print(
        "TOONFORGE PERSONALITY GESTURE SUCCESS"
    )


if __name__ == "__main__":

    main()

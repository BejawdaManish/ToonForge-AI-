import bpy
import os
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
    "listen_surprised",
    "listen_defensive",
    "listen_happy",
    "listen_sad"
]

FRAMES = 60
FPS = 30
TOLERANCE = 0.0001

SIDES = ("Left", "Right")

LIMITS = {
    "arms": 1.40,
    "elbows": 2.10,
    "hands": 0.70
}


def matrix_error(before, after):

    return max(
        abs(before[r][c] - after[r][c])
        for r in range(4)
        for c in range(4)
    )


def test_gesture(scene, rig, library,
                 proportions, gesture):

    library.reset_pose()
    bpy.context.view_layer.update()

    head_before = (
        rig["head"].matrix_world.copy()
    )

    root_before = (
        rig["root"].matrix_world.copy()
    )

    maximum_rotation = 0.0
    maximum_length_error = 0.0
    maximum_head_error = 0.0
    rotation_checks = 0

    for frame in range(FRAMES):

        t = frame / FPS

        strength = min(
            1.0,
            frame / 8.0,
            (FRAMES - 1 - frame) / 8.0
        )

        library.apply(
            gesture,
            t,
            strength,
            adaptive=True
        )

        bpy.context.view_layer.update()

        for side in SIDES:

            for group, limit in LIMITS.items():

                controller = rig[group][side]

                rotation = tuple(
                    controller.rotation_euler
                )

                if not all(
                    math.isfinite(v)
                    for v in rotation
                ):
                    raise RuntimeError(
                        "Non-finite rotation"
                    )

                if any(
                    abs(v) > limit + TOLERANCE
                    for v in rotation
                ):
                    raise RuntimeError(
                        "Rotation limit exceeded"
                    )

                maximum_rotation = max(
                    maximum_rotation,
                    max(abs(v) for v in rotation)
                )

                rotation_checks += 1

            inverse = (
                rig["root"].matrix_world.inverted()
            )

            shoulder = inverse @ (
                rig["arms"][side]
                .matrix_world.translation
            )

            elbow = inverse @ (
                rig["elbows"][side]
                .matrix_world.translation
            )

            wrist = inverse @ (
                rig["hands"][side]
                .matrix_world.translation
            )

            upper = (elbow - shoulder).length
            forearm = (wrist - elbow).length

            reference = proportions["sides"][side]

            error = max(
                abs(upper - reference["upper_arm"]),
                abs(forearm - reference["forearm"])
            )

            maximum_length_error = max(
                maximum_length_error, error
            )

            if error > TOLERANCE:
                raise RuntimeError(
                    "Arm segment length changed"
                )

        head_error = matrix_error(
            head_before,
            rig["head"].matrix_world
        )

        maximum_head_error = max(
            maximum_head_error,
            head_error
        )

        if head_error > TOLERANCE:
            raise RuntimeError(
                "Head transform changed"
            )

        if matrix_error(
            root_before,
            rig["root"].matrix_world
        ) > TOLERANCE:

            raise RuntimeError(
                "Root transform changed"
            )

    if maximum_rotation < 0.0001:
        raise RuntimeError(
            "Gesture produced no movement"
        )

    library.reset_pose()
    bpy.context.view_layer.update()

    print(
        "GESTURE:", gesture,
        "| FRAMES:", FRAMES,
        "| ROTATION CHECKS:", rotation_checks,
        "| STATUS: PASSED"
    )

    return {
        "gesture": gesture,
        "frames": FRAMES,
        "rotation_checks": rotation_checks,
        "maximum_rotation": maximum_rotation,
        "maximum_length_error": maximum_length_error,
        "maximum_head_error": maximum_head_error,
        "status": "passed"
    }


def main():

    start_time = time.time()

    advanced = os.getenv("TOONFORGE_ADVANCED_BODY") == "1"

    source = (
        ROOT / "outputs/full_body/characters"
        if advanced else
        ROOT / "assets/characters/templates"
    )

    print("ADVANCED BODY MODE:", advanced)

    templates = sorted(
        source
        .glob("*.blend")
    )

    if not templates:
        raise RuntimeError("No character templates")

    results = []

    for path in templates:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)
        print("=" * 60)

        bpy.ops.wm.open_mainfile(
            filepath=str(path)
        )

        scene = bpy.context.scene

        scene.frame_set(scene.frame_start)

        rig = resolve_controllers(
            scene,
            prefix="A__" if advanced else ""
        )

        proportions = measure_proportions(rig)

        library = UniversalGestureLibrary(
            rig,
            proportions
        )

        for gesture in GESTURES:

            try:

                result = test_gesture(
                    scene,
                    rig,
                    library,
                    proportions,
                    gesture
                )

            except Exception as exc:

                library.reset_pose()
                bpy.context.view_layer.update()

                result = {
                    "gesture": gesture,
                    "status": "failed",
                    "error": str(exc)
                }

                print(
                    "FAILED:", gesture,
                    str(exc)
                )

            result["character"] = path.stem

            results.append(result)

    passed = sum(
        r["status"] == "passed"
        for r in results
    )

    failed = len(results) - passed

    total_frames = sum(
        r.get("frames", 0)
        for r in results
    )

    total_checks = sum(
        r.get("rotation_checks", 0)
        for r in results
    )

    output = ROOT / "outputs/adaptive_gestures"

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    report = output / (
        "advanced_gesture_compatibility_report.json"
        if advanced else
        "gesture_compatibility_report.json"
    )

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TOONFORGE GESTURE COMPATIBILITY SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(templates))
    print("GESTURES PER CHARACTER:", len(GESTURES))
    print("TOTAL TESTS:", len(results))
    print("PASSED:", passed)
    print("FAILED:", failed)
    print("TOTAL FRAMES:", total_frames)
    print("ROTATION CHECKS:", total_checks)

    print(
        "EXECUTION TIME:",
        round(time.time() - start_time, 3)
    )

    print("REPORT:", report)

    if failed:
        raise RuntimeError(
            "Gesture compatibility failed"
        )

    print("TOONFORGE UNIVERSAL GESTURE SUCCESS")


if __name__ == "__main__":
    main()

import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_head_motion_engine import (
    resolve_head_controller,
    matrix_error
)

from universal_head_motion_library import (
    MOTIONS,
    evaluate_motion
)

from emotion_head_motion_engine import (
    EmotionHeadMotion
)

FPS = 30
FRAMES = 60
TOLERANCE = 0.0001

LIMITS = tuple(
    math.radians(v)
    for v in (20, 20, 25)
)

NAMES = [
    name for name in MOTIONS
    if name != "neutral"
]


def test_motion(scene, rig, components,
                engine, name):

    engine.reset()

    bpy.context.view_layer.update()

    head = rig["head"]

    inverse = head.matrix_world.inverted()

    relative = {
        obj.name: inverse @ obj.matrix_world
        for obj in components
    }

    component_names = set(relative)

    body = {
        obj.name: obj.matrix_world.copy()
        for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
        and obj.name not in component_names
    }

    max_face_error = 0.0
    max_body_error = 0.0
    max_rotation = 0.0

    rotation_checks = 0
    face_checks = 0
    body_checks = 0

    for frame in range(FRAMES):

        t = frame / FPS

        weight = min(
            1.0,
            frame / 8.0,
            (FRAMES - 1 - frame) / 8.0
        )

        strength = weight * weight * (
            3.0 - 2.0 * weight
        )

        rotation = engine.apply(
            name, t, strength
        )

        expected = tuple(
            max(
                -limit,
                min(
                    limit,
                    math.radians(
                        value * strength
                    )
                )
            )
            for value, limit in zip(
                evaluate_motion(name, t),
                LIMITS
            )
        )

        for actual, target, limit in zip(
            rotation, expected, LIMITS
        ):

            if not math.isfinite(actual):
                raise RuntimeError(
                    "Invalid rotation"
                )

            if abs(actual) > limit + TOLERANCE:
                raise RuntimeError(
                    "Rotation limit exceeded"
                )

            if abs(actual - target) > TOLERANCE:
                raise RuntimeError(
                    "Motion formula mismatch"
                )

            max_rotation = max(
                max_rotation, abs(actual)
            )

            rotation_checks += 1

        bpy.context.view_layer.update()

        inverse = head.matrix_world.inverted()

        for obj in components:

            actual = inverse @ obj.matrix_world

            error = matrix_error(
                relative[obj.name],
                actual
            )

            max_face_error = max(
                max_face_error, error
            )

            if error > TOLERANCE:
                raise RuntimeError(
                    f"Facial geometry changed: {obj.name}"
                )

            face_checks += 1

        for obj_name, original in body.items():

            error = matrix_error(
                original,
                scene.objects[obj_name].matrix_world
            )

            max_body_error = max(
                max_body_error, error
            )

            if error > TOLERANCE:
                raise RuntimeError(
                    f"Body moved: {obj_name}"
                )

            body_checks += 1

    if max_rotation < TOLERANCE:
        raise RuntimeError("No head movement")

    if any(
        abs(v) > TOLERANCE
        for v in head.rotation_euler
    ):
        raise RuntimeError(
            "Neutral pose not restored"
        )

    engine.reset()

    bpy.context.view_layer.update()

    return {
        "motion": name,
        "frames": FRAMES,
        "rotation_checks": rotation_checks,
        "facial_checks": face_checks,
        "body_checks": body_checks,
        "maximum_facial_error": max_face_error,
        "maximum_body_error": max_body_error,
        "maximum_rotation_degrees": math.degrees(
            max_rotation
        ),
        "status": "passed"
    }


def main():

    start = time.time()

    templates = sorted(
        (ROOT / "assets/characters/templates")
        .glob("*.blend")
    )

    if not templates:
        raise RuntimeError("No character templates")

    results = []

    for path in templates:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)

        bpy.ops.wm.open_mainfile(
            filepath=str(path)
        )

        scene = bpy.context.scene

        scene.frame_set(scene.frame_start)

        rig, components = resolve_head_controller(
            scene
        )

        engine = EmotionHeadMotion(
            rig, intensity=1.0
        )

        for name in NAMES:

            try:

                result = test_motion(
                    scene,
                    rig,
                    components,
                    engine,
                    name
                )

                print(
                    "MOTION:", name,
                    "| FRAMES:", FRAMES,
                    "| PASSED"
                )

            except Exception as exc:

                engine.reset()

                bpy.context.view_layer.update()

                result = {
                    "motion": name,
                    "status": "failed",
                    "error": str(exc)
                }

                print(
                    "FAILED:", name, str(exc)
                )

            result["character"] = path.stem

            results.append(result)

    passed = sum(
        r["status"] == "passed"
        for r in results
    )

    failed = len(results) - passed

    output = ROOT / "outputs/universal_head_motion"

    output.mkdir(parents=True, exist_ok=True)

    report = output / "emotion_motion_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TOONFORGE EMOTION HEAD MOTION SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(templates))
    print("MOTIONS PER CHARACTER:", len(NAMES))
    print("TOTAL TESTS:", len(results))
    print("PASSED:", passed)
    print("FAILED:", failed)

    for key in (
        "frames",
        "rotation_checks",
        "facial_checks",
        "body_checks"
    ):

        print(
            key.upper(),
            sum(r.get(key, 0) for r in results)
        )

    print(
        "EXECUTION TIME:",
        round(time.time() - start, 3)
    )

    print("REPORT:", report)

    if failed:
        raise RuntimeError(
            "Emotion head motion compatibility failed"
        )

    print("TOONFORGE EMOTION HEAD MOTION SUCCESS")


if __name__ == "__main__":
    main()

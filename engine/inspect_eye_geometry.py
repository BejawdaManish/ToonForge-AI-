
import bpy
import sys
import json
import math

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    geometry_center,
    apply_expression,
    NEUTRAL
)

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/gaze"

TOLERANCE = 0.0001


def vector_data(vector):

    return [
        round(float(value), 6)
        for value in vector
    ]


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def inspect_character(path):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(1)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    apply_expression(face, NEUTRAL)

    bpy.context.view_layer.update()

    result = {
        "character": path.stem,
        "eyes": {}
    }

    head = rig["head"]

    head_inverse = head.matrix_world.inverted()

    for side in ("Left", "Right"):

        controller = face["eyes"][side]["controller"]

        eye = scene.objects[f"{side}_Eye"]

        white = scene.objects[f"{side}_Eye_White"]

        iris = scene.objects[f"{side}_Eye_Iris"]

        pupil = scene.objects[f"{side}_Pupil"]

        highlight = scene.objects[
            f"{side}_Eye_Highlight"
        ]

        objects = [
            eye,
            white,
            iris,
            pupil,
            highlight
        ]

        center = geometry_center(eye)

        iris_center = geometry_center(iris)

        pupil_center = geometry_center(pupil)

        white_center = geometry_center(white)

        direction = pupil_center - center

        if direction.length <= TOLERANCE:

            raise RuntimeError(
                f"Invalid gaze direction: {side}"
            )

        forward = direction.normalized()

        local_forward = (
            head_inverse.to_3x3() @ forward
        ).normalized()

        if not all(
            math.isfinite(v)
            for v in local_forward
        ):

            raise RuntimeError(
                "Invalid forward direction"
            )

        for obj in objects:

            if obj.parent != controller:

                raise RuntimeError(
                    f"Unexpected parent: {obj.name}"
                )

        data = {
            "controller": controller.name,
            "controller_position":
                vector_data(
                    controller.matrix_world.translation
                ),
            "eye_center": vector_data(center),
            "white_center":
                vector_data(white_center),
            "iris_center":
                vector_data(iris_center),
            "pupil_center":
                vector_data(pupil_center),
            "highlight_center":
                vector_data(
                    geometry_center(highlight)
                ),
            "eye_dimensions":
                vector_data(eye.dimensions),
            "white_dimensions":
                vector_data(white.dimensions),
            "iris_dimensions":
                vector_data(iris.dimensions),
            "pupil_dimensions":
                vector_data(pupil.dimensions),
            "forward_world":
                vector_data(forward),
            "forward_head_space":
                vector_data(local_forward),
            "pupil_distance":
                round(direction.length, 6),
            "geometry_count": len(objects)
        }

        result["eyes"][side] = data

        print("\nEYE:", side)

        for key, value in data.items():

            print(key.upper(), ":", value)

    # Verify existing blinking remains functional.

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
    }

    open_heights = {
        side: scene.objects[
            f"{side}_Eye"
        ].dimensions.z
        for side in ("Left", "Right")
    }

    apply_expression(
        face,
        NEUTRAL,
        blink=0.07
    )

    blink_ratios = {}

    for side in ("Left", "Right"):

        closed_height = scene.objects[
            f"{side}_Eye"
        ].dimensions.z

        ratio = closed_height / open_heights[side]

        if ratio >= 0.15:

            raise RuntimeError(
                f"Blink calibration failed: {side}"
            )

        blink_ratios[side] = ratio

    apply_expression(face, NEUTRAL)

    bpy.context.view_layer.update()

    maximum_error = max(
        matrix_error(
            original[obj.name],
            obj.matrix_world
        )
        for obj in rig["objects"]
    )

    if maximum_error > TOLERANCE:

        raise RuntimeError(
            "Neutral pose restoration failed"
        )

    result["blink_ratios"] = blink_ratios

    result["restoration_error"] = maximum_error

    print("BLINK CALIBRATION: PASSED")
    print("RESTORATION ERROR:", maximum_error)
    print("EYE GEOMETRY: PASSED")

    return result


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    paths = sorted(ASSETS.glob("*.blend"))

    if not paths:

        raise RuntimeError(
            "No character templates found"
        )

    results = []
    failures = []

    for path in paths:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)
        print("=" * 60)

        try:

            results.append(
                inspect_character(path)
            )

        except Exception as error:

            failures.append({
                "character": path.stem,
                "error": str(error)
            })

            print("FAILED:", error)

    summary = {
        "total_characters": len(paths),
        "passed": len(results),
        "failed": len(failures),
        "eyes_inspected": len(results) * 2,
        "eye_components_inspected":
            len(results) * 10,
        "characters": results,
        "failures": failures
    }

    report = OUTPUT / "eye_geometry_report.json"

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TOONFORGE EYE GEOMETRY SUMMARY")
    print("=" * 60)

    for key in (
        "total_characters",
        "passed",
        "failed",
        "eyes_inspected",
        "eye_components_inspected"
    ):

        print(key.upper(), ":", summary[key])

    print("REPORT:", report)

    if failures:

        raise RuntimeError(
            "Eye geometry inspection failed"
        )

    print("TOONFORGE EYE GEOMETRY SUCCESS")


if __name__ == "__main__":

    main()

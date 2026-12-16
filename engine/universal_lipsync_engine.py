
import bpy
import sys
import math
import argparse

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers,
    create_controller,
    attach
)

from universal_facial_engine import (
    build_face,
    geometry_center,
    configure_camera
)

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/universal_lipsync"

FPS = 30

# =====================================
# GEOMETRY UTILITIES
# =====================================

def world_dimensions(obj):

    bpy.context.view_layer.update()

    points = [
        obj.matrix_world @ Vector(point)
        for point in obj.bound_box
    ]

    return Vector([
        max(p[i] for p in points)
        - min(p[i] for p in points)
        for i in range(3)
    ])


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


# =====================================
# UNIVERSAL MOUTH CONTROLLER
# =====================================

def build_mouth(scene, rig):

    mouth = scene.objects.get("Mouth")
    tongue = scene.objects.get("Tongue")

    if mouth is None or tongue is None:

        raise RuntimeError(
            "Mouth or Tongue object missing"
        )

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in (mouth, tongue)
    }

    center = geometry_center(mouth)

    dimensions = world_dimensions(mouth)

    if dimensions.x <= 0 or dimensions.z <= 0:

        raise RuntimeError("Invalid mouth geometry")

    controller = create_controller(
        scene,
        "Face_Mouth_Controller",
        center,
        rig["head"],
        size=0.10
    )

    attach(mouth, controller)

    tongue_controller = create_controller(
        scene,
        "Face_Tongue_Controller",
        geometry_center(tongue),
        controller,
        size=0.05
    )

    attach(tongue, tongue_controller)

    bpy.context.view_layer.update()

    error = max(
        matrix_error(
            original[obj.name],
            obj.matrix_world
        )
        for obj in (mouth, tongue)
    )

    if error > 0.0001:

        raise RuntimeError(
            f"Mouth rest pose changed: {error}"
        )

    # Prevent tongue protrusion during initial testing.

    tongue.hide_render = True
    tongue.hide_set(True)

    print("MOUTH CONTROLLERS: 2")

    print(
        "MOUTH CENTER:",
        tuple(round(v, 4) for v in center)
    )

    print(
        "MOUTH DIMENSIONS:",
        tuple(round(v, 4) for v in dimensions)
    )

    print("MOUTH REST ERROR:", error)

    return {
        "mouth": mouth,
        "tongue": tongue,
        "controller": controller,
        "tongue_controller": tongue_controller,
        "base_dimensions": dimensions,
        "base_center": center
    }


# =====================================
# MOUTH MOVEMENT
# =====================================

def apply_mouth(mouth_rig, width=1.0, opening=1.0):

    if not (
        math.isfinite(width)
        and math.isfinite(opening)
        and width > 0
        and opening > 0
    ):

        raise ValueError("Invalid mouth scale")

    controller = mouth_rig["controller"]

    controller.scale = (
        width,
        1.0,
        opening
    )

    bpy.context.view_layer.update()


# =====================================
# AUTOMATED VERIFICATION
# =====================================

def verify_mouth(scene, rig, mouth_rig):

    mouth = mouth_rig["mouth"]

    apply_mouth(mouth_rig)

    original = world_dimensions(mouth)

    center = geometry_center(mouth)

    protected = [
        "Head",
        "Left_Eye",
        "Right_Eye",
        "Head_Left_Eyebrow",
        "Head_Right_Eyebrow"
    ]

    original_face = {
        name: scene.objects[name].matrix_world.copy()
        for name in protected
    }

    tests = {
        "neutral": (1.0, 1.0),
        "closed": (0.85, 0.10),
        "wide": (1.20, 1.0),
        "open": (0.95, 1.65),
        "rounded": (0.50, 1.05)
    }

    for name, (width, opening) in tests.items():

        apply_mouth(
            mouth_rig,
            width,
            opening
        )

        current = world_dimensions(mouth)

        expected_width = original.x * width

        expected_height = original.z * opening

        if abs(
            current.x - expected_width
        ) > 0.0001:

            raise RuntimeError(
                f"Mouth width failed: {name}"
            )

        if abs(
            current.z - expected_height
        ) > 0.0001:

            raise RuntimeError(
                f"Mouth opening failed: {name}"
            )

        if (
            geometry_center(mouth) - center
        ).length > 0.0001:

            raise RuntimeError(
                f"Mouth pivot drift: {name}"
            )

        for obj_name, before in original_face.items():

            after = scene.objects[obj_name].matrix_world

            if matrix_error(before, after) > 0.0001:

                raise RuntimeError(
                    f"Unexpected movement: {obj_name}"
                )

        print("MOUTH MOVEMENT PASSED:", name)

    # Verify mouth follows the head controller.

    apply_mouth(mouth_rig)

    head = rig["head"]

    base_rotation = head.rotation_euler.copy()

    before = geometry_center(mouth)

    head.rotation_euler.y += math.radians(20)

    bpy.context.view_layer.update()

    after = geometry_center(mouth)

    movement = (after - before).length

    head.rotation_euler = base_rotation

    bpy.context.view_layer.update()

    if movement < 0.0001:

        raise RuntimeError(
            "Mouth did not follow head movement"
        )

    if (
        geometry_center(mouth) - before
    ).length > 0.0001:

        raise RuntimeError(
            "Mouth failed to restore after head rotation"
        )

    print("MOUTH HEAD INHERITANCE: PASSED")
    print("MOUTH CENTER STABILITY: PASSED")
    print("FACIAL ISOLATION: PASSED")
    print("UNIVERSAL MOUTH COMPATIBILITY: PASSED")


# =====================================
# SIMPLE MOVEMENT DEMO
# =====================================

def create_demo(scene, mouth_rig):

    poses = [
        (1,   1.0, 1.0),
        (20,  0.85, 0.10),
        (40,  0.95, 1.65),
        (60,  0.50, 1.05),
        (80,  1.20, 1.0),
        (100, 0.85, 0.10),
        (120, 1.0, 1.0)
    ]

    scene.frame_start = 1
    scene.frame_end = 120

    scene.render.fps = FPS
    scene.render.fps_base = 1

    for frame, width, opening in poses:

        apply_mouth(
            mouth_rig,
            width,
            opening
        )

        mouth_rig["controller"].keyframe_insert(
            data_path="scale",
            frame=frame
        )

    scene.frame_set(1)

    print("MOUTH DEMO FRAMES: 120")


# =====================================
# CHARACTER PROCESSING
# =====================================

def process_character(path, args):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    verify_mouth(scene, rig, mouth_rig)

    scene["universal_mouth_controllers"] = True

    if args.demo:

        create_demo(scene, mouth_rig)

    if args.save:

        configure_camera(scene)

        OUTPUT.mkdir(
            parents=True,
            exist_ok=True
        )

        suffix = (
            "demo" if args.demo
            else "controlled"
        )

        destination = OUTPUT / (
            f"{path.stem}_mouth_{suffix}.blend"
        )

        bpy.context.preferences.filepaths.save_version = 0

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        print("SAVED:", destination)


# =====================================
# COMMAND LINE
# =====================================

def main():

    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group(
        required=True
    )

    group.add_argument("--character")

    group.add_argument(
        "--all",
        action="store_true"
    )

    parser.add_argument(
        "--save",
        action="store_true"
    )

    parser.add_argument(
        "--demo",
        action="store_true"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    if args.demo and not args.save:

        parser.error("--demo requires --save")

    paths = sorted(ASSETS.glob("*.blend"))

    if args.character:

        paths = [
            path for path in paths
            if path.stem == args.character
        ]

    if not paths:

        raise RuntimeError("No matching characters")

    passed = 0
    failed = 0

    for path in paths:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)
        print("=" * 60)

        try:

            process_character(path, args)

            passed += 1

        except Exception as error:

            failed += 1

            print("FAILED:", error)

    print("\n" + "=" * 60)
    print("TOONFORGE MOUTH SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(paths))
    print("PASSED:", passed)
    print("FAILED:", failed)

    if failed:

        raise RuntimeError(
            "Universal mouth compatibility failed"
        )

    print("TOONFORGE UNIVERSAL MOUTH SUCCESS")


if __name__ == "__main__":

    main()

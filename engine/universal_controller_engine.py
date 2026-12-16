
import bpy
import sys
import json
import math
import argparse

from pathlib import Path
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/universal_controllers"


# ===================================
# HEAD COMPONENT IDENTIFICATION
# ===================================

def is_head_component(obj):

    name = obj.name

    return (
        name == "Head"
        or name.startswith("Head_")
        or name.startswith("Left_Eye")
        or name.startswith("Right_Eye")
        or name in {
            "Left_Pupil",
            "Right_Pupil",
            "Mouth",
            "Tongue"
        }
    )


# ===================================
# CHARACTER GEOMETRY
# ===================================

def get_character_objects(scene):

    return [
        obj for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
        and obj.name != "Ground"
    ]


# ===================================
# READ PROPORTION-AWARE PIVOTS
# ===================================

def get_pivot(scene, key, base_position):

    if key in scene:

        position = Vector(scene[key])

    else:

        # Compatibility fallback for older templates.

        config = json.loads(
            scene["character_template"]
        )

        body = config["body"]

        width = float(
            body.get("width_scale", 1.0)
        )

        height = float(
            body.get("height_scale", 1.0)
        )

        x, y, z = base_position

        position = Vector((
            x * width,
            y * width,
            z * height
        ))

        print("PIVOT FALLBACK:", key)

    if len(position) != 3 or not all(
        math.isfinite(value)
        for value in position
    ):
        raise ValueError(
            f"Invalid pivot: {key}"
        )

    return position


# ===================================
# SAFE PARENTING
# ===================================

def attach(obj, parent):

    bpy.context.view_layer.update()

    world = obj.matrix_world.copy()

    obj.parent = parent

    obj.matrix_parent_inverse = (
        parent.matrix_world.inverted()
    )

    obj.matrix_world = world

    bpy.context.view_layer.update()


# ===================================
# CREATE EMPTY CONTROLLER
# ===================================

def create_controller(
    scene,
    name,
    position,
    parent=None,
    size=0.15
):

    if bpy.data.objects.get(name):
        raise RuntimeError(
            f"Controller already exists: {name}"
        )

    obj = bpy.data.objects.new(
        name,
        None
    )

    scene.collection.objects.link(obj)

    obj.location = position

    obj.empty_display_type = "PLAIN_AXES"

    obj.empty_display_size = size

    obj.rotation_mode = "XYZ"

    bpy.context.view_layer.update()

    if parent is not None:

        attach(obj, parent)

    print(
        "CONTROLLER:",
        name,
        tuple(round(v, 3) for v in position)
    )

    return obj


# ===================================
# BUILD UNIVERSAL CONTROLLERS
# ===================================

def build_controllers(scene):

    character_objects = get_character_objects(
        scene
    )

    if not character_objects:
        raise RuntimeError(
            "No character geometry found"
        )

    for obj in character_objects:

        if obj.parent is not None:

            raise RuntimeError(
                f"Unexpected parent: {obj.name}"
            )

    required = [
        "Head",
        "Body",
        "Mouth",
        "Left_Upper_Arm",
        "Left_Forearm",
        "Left_Hand",
        "Right_Upper_Arm",
        "Right_Forearm",
        "Right_Hand"
    ]

    for name in required:

        if scene.objects.get(name) is None:

            raise RuntimeError(
                f"Missing object: {name}"
            )

    original_matrices = {
        obj.name: obj.matrix_world.copy()
        for obj in character_objects
    }

    root = create_controller(
        scene,
        "Root_Controller",
        (0, 0, 0),
        size=0.35
    )

    head = create_controller(
        scene,
        "Head_Motion_Controller",
        get_pivot(
            scene,
            "head_pivot",
            (0, 0, 2.65)
        ),
        root,
        size=0.25
    )

    arms = {}
    elbows = {}
    hands = {}

    attached = set()

    # Create arm hierarchies.

    for side, sign in [
        ("Left", -1),
        ("Right", 1)
    ]:

        arms[side] = create_controller(
            scene,
            f"Gesture_{side}_Shoulder",
            get_pivot(
                scene,
                f"{side}_shoulder_pivot",
                (sign * 0.4, 0, 2.3)
            ),
            root
        )

        elbows[side] = create_controller(
            scene,
            f"Gesture_{side}_Elbow",
            get_pivot(
                scene,
                f"{side}_elbow_pivot",
                (sign * 0.85, 0, 1.85)
            ),
            arms[side]
        )

        hands[side] = create_controller(
            scene,
            f"Gesture_{side}_Wrist",
            get_pivot(
                scene,
                f"{side}_wrist_pivot",
                (sign * 0.7, 0, 1.45)
            ),
            elbows[side]
        )

        for suffix, controller in [
            ("Upper_Arm", arms[side]),
            ("Forearm", elbows[side]),
            ("Hand", hands[side])
        ]:

            name = f"{side}_{suffix}"

            obj = scene.objects[name]

            attach(obj, controller)

            attached.add(name)

    # Attach facial geometry and accessories.

    head_count = 0
    body_count = 0

    for obj in character_objects:

        if obj.name in attached:
            continue

        if is_head_component(obj):

            attach(obj, head)

            head_count += 1

        else:

            attach(obj, root)

            body_count += 1

        attached.add(obj.name)

    bpy.context.view_layer.update()

    # Verify original transforms are preserved.

    maximum_error = 0.0

    for obj in character_objects:

        before = original_matrices[obj.name]
        after = obj.matrix_world

        error = max(
            abs(before[r][c] - after[r][c])
            for r in range(4)
            for c in range(4)
        )

        maximum_error = max(
            maximum_error,
            error
        )

        if error > 0.0001:

            raise RuntimeError(
                f"Rest pose changed: {obj.name}"
            )

    controls = [
        root,
        head,
        *arms.values(),
        *elbows.values(),
        *hands.values()
    ]

    if len(attached) != len(character_objects):

        raise RuntimeError(
            "Incomplete geometry attachment"
        )

    scene["universal_controllers"] = True

    print("CONTROLLERS:", len(controls))
    print("HEAD COMPONENTS:", head_count)
    print("ARM COMPONENTS:", 6)
    print("BODY COMPONENTS:", body_count)
    print("TOTAL ATTACHED:", len(attached))
    print("REST POSE ERROR:", maximum_error)

    return {
        "root": root,
        "head": head,
        "arms": arms,
        "elbows": elbows,
        "hands": hands,
        "controls": controls,
        "objects": character_objects
    }


# ===================================
# CONTROLLER MOVEMENT TEST
# ===================================

def verify_movement(rig):

    head = rig["head"]
    root = rig["root"]

    scene = bpy.context.scene

    def position(name):

        bpy.context.view_layer.update()

        obj = scene.objects[name]

        # Mesh origins may be baked at zero.
        # Test actual geometry instead.

        center = sum(
            (Vector(v) for v in obj.bound_box),
            Vector((0, 0, 0))
        ) / 8.0

        return obj.matrix_world @ center

    def verify_rotation(
        controller,
        axis,
        angle,
        moving,
        stationary
    ):

        names = moving + stationary

        before = {
            name: position(name)
            for name in names
        }

        original = (
            controller.rotation_euler.copy()
        )

        try:

            controller.rotation_euler[axis] += angle

            bpy.context.view_layer.update()

            for name in moving:

                distance = (
                    position(name) - before[name]
                ).length

                if distance < 0.0001:

                    raise RuntimeError(
                        f"Object did not move: {name}"
                    )

            for name in stationary:

                distance = (
                    position(name) - before[name]
                ).length

                if distance > 0.0001:

                    raise RuntimeError(
                        f"Unexpected movement: {name}"
                    )

        finally:

            controller.rotation_euler = original

            bpy.context.view_layer.update()

    # Head movement must not move the torso.

    verify_rotation(
        head,
        1,
        math.radians(15),
        ["Head", "Mouth", "Left_Eye", "Right_Eye"],
        ["Body", "Left_Hand", "Right_Hand"]
    )

    print("HEAD MOVEMENT: PASSED")

    # Test independent arm hierarchies.

    for side, other in [
        ("Left", "Right"),
        ("Right", "Left")
    ]:

        verify_rotation(
            rig["arms"][side],
            1,
            math.radians(25),
            [
                f"{side}_Upper_Arm",
                f"{side}_Forearm",
                f"{side}_Hand"
            ],
            ["Head", "Body", f"{other}_Hand"]
        )

        verify_rotation(
            rig["elbows"][side],
            0,
            math.radians(30),
            [
                f"{side}_Forearm",
                f"{side}_Hand"
            ],
            [f"{side}_Upper_Arm", "Body"]
        )

        verify_rotation(
            rig["hands"][side],
            0,
            math.radians(20),
            [f"{side}_Hand"],
            [f"{side}_Forearm", "Body"]
        )

        print(
            f"{side.upper()} ARM MOVEMENT: PASSED"
        )

    # Test whole-character movement.

    before = {
        obj.name: position(obj.name)
        for obj in rig["objects"]
    }

    original = root.location.copy()

    offset = Vector((0.5, 0, 0))

    try:

        root.location += offset

        bpy.context.view_layer.update()

        for name, start in before.items():

            error = (
                position(name) - start - offset
            ).length

            if error > 0.0001:

                raise RuntimeError(
                    f"Root movement failed: {name}"
                )

    finally:

        root.location = original

        bpy.context.view_layer.update()

    print("ROOT MOVEMENT: PASSED")

    return True


# ===================================
# OPTIONAL ANIMATION DEMO
# ===================================

def create_demo(scene, rig):

    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 30
    scene.render.fps_base = 1

    for frame in range(1, 121):

        t = (frame - 1) / 30.0

        rig["head"].rotation_euler = (
            0.06 * math.sin(t * 3),
            0.12 * math.sin(t * 2),
            0
        )

        for side, sign in [
            ("Left", -1),
            ("Right", 1)
        ]:

            rig["arms"][side].rotation_euler = (
                0,
                -sign * (
                    0.25 + 0.15 * math.sin(t * 3)
                ),
                0
            )

            rig["elbows"][side].rotation_euler = (
                -0.35 - 0.2 * math.sin(t * 4),
                0,
                0
            )

            rig["hands"][side].rotation_euler = (
                0,
                0.1 * math.sin(t * 5),
                0
            )

        for controller in rig["controls"]:

            controller.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

    scene.frame_set(1)

    print("DEMO FRAMES:", scene.frame_end)


# ===================================
# PROCESS CHARACTER
# ===================================

def process_character(path, save=False, demo=False):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    verify_movement(rig)

    if demo:

        create_demo(scene, rig)

    if save:

        OUTPUT.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = OUTPUT / (
            f"{path.stem}_controlled.blend"
        )

        bpy.context.preferences.filepaths.save_version = 0

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        print("SAVED:", destination)

    print("CHARACTER CONTROLLER TEST: PASSED")


# ===================================
# COMMAND LINE
# ===================================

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

        raise RuntimeError(
            "No matching character assets"
        )

    passed = 0
    failed = 0

    for path in paths:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)
        print("=" * 60)

        try:

            process_character(
                path,
                save=args.save,
                demo=args.demo
            )

            passed += 1

        except Exception as error:

            failed += 1

            print("FAILED:", error)

    print("\n" + "=" * 60)
    print("TOONFORGE CONTROLLER SUMMARY")
    print("=" * 60)
    print("TOTAL CHARACTERS:", len(paths))
    print("PASSED:", passed)
    print("FAILED:", failed)

    if failed:

        raise RuntimeError(
            "Controller compatibility test failed"
        )

    print("TOONFORGE UNIVERSAL CONTROLLER SUCCESS")
    print("=" * 60)


if __name__ == "__main__":

    main()

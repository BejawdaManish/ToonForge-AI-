import bpy
import sys
import math
import json

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from personality_engine import load_profile
from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

template = (
    ROOT / "assets/characters/templates/gamer_01.blend"
)

bpy.ops.wm.open_mainfile(
    filepath=str(template)
)

scene = bpy.context.scene

rig = build_controllers(scene)

profile = load_profile("gamer_01")

engine = AdaptiveContextGestureEngine(
    rig,
    profile
)

engine.reset()

rest = engine.get_rest_pose()

hand = next(
    obj for obj in rig["objects"]
    if obj.name == "Right_Hand"
)


def hand_center():

    return sum(
        (
            hand.matrix_world @ Vector(corner)
            for corner in hand.bound_box
        ),
        Vector((0, 0, 0))
    ) / 8


baseline = hand_center()

joints = {
    "shoulder": rig["arms"]["Right"],
    "elbow": rig["elbows"]["Right"],
    "wrist": rig["hands"]["Right"]
}

angles = (-60, -30, 30, 60)

results = []

scene.frame_start = 1
scene.render.fps = 30

frame = 1

for marker in list(scene.timeline_markers):

    scene.timeline_markers.remove(marker)


def key_pose(frame):

    for controller in engine.controls:

        controller.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )


for joint, controller in joints.items():

    limit = engine.library.LIMITS[joint]

    for axis, axis_name in enumerate("XYZ"):

        for angle in angles:

            scene.frame_set(frame)

            engine.reset()

            key_pose(frame)

            scene.timeline_markers.new(
                f"{joint}_{axis_name}_{angle:+d}",
                frame=frame
            )

            pose = list(rest[controller.name])

            pose[axis] = max(
                -limit,
                min(
                    limit,
                    pose[axis] + math.radians(angle)
                )
            )

            controller.rotation_euler = pose

            bpy.context.view_layer.update()

            position = hand_center()

            delta = position - baseline

            applied_angle = math.degrees(
                pose[axis] - rest[controller.name][axis]
            )

            result = {
                "joint": joint,
                "axis": axis_name,
                "requested_angle": angle,
                "applied_angle": round(applied_angle, 3),
                "hand_x": round(position.x, 4),
                "hand_y": round(position.y, 4),
                "hand_z": round(position.z, 4),
                "delta_x": round(delta.x, 4),
                "delta_y": round(delta.y, 4),
                "delta_z": round(delta.z, 4)
            }

            results.append(result)

            print(
                f"{joint:8s} "
                f"{axis_name} "
                f"{angle:+4d} | "
                f"DX={delta.x:+.4f} "
                f"DY={delta.y:+.4f} "
                f"DZ={delta.z:+.4f}"
            )

            key_pose(frame + 10)

            key_pose(frame + 20)

            engine.reset()

            key_pose(frame + 29)

            frame += 30


scene.frame_end = frame - 1

scene.frame_set(1)

# Add front-facing camera.

bpy.ops.object.camera_add(
    location=(0, -12, 2.7)
)

camera = bpy.context.object

camera.rotation_euler = (
    Vector((0, 0, 2))
    - camera.location
).to_track_quat(
    "-Z", "Y"
).to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.5

scene.camera = camera

scene.render.resolution_x = 720
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            space = area.spaces.active

            space.shading.type = "MATERIAL"

            space.overlay.show_overlays = False

            space.region_3d.view_perspective = (
                "CAMERA"
            )


ranked = sorted(
    results,
    key=lambda item: item["delta_z"],
    reverse=True
)

report = {
    "character": "gamer_01",
    "baseline_hand_position": list(baseline),
    "total_calibrations": len(results),
    "results": results,
    "highest_hand_positions": ranked[:10]
}

report_path = (
    OUTPUT / "gesture_axis_calibration_report.json"
)

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

blend_path = (
    OUTPUT / "gesture_axis_calibration.blend"
)

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

print("\n" + "=" * 60)
print("GESTURE AXIS CALIBRATION SUMMARY")
print("=" * 60)

print("CHARACTER: gamer_01")
print("JOINTS:", len(joints))
print("AXES: 3")
print("ANGLES PER AXIS:", len(angles))
print("TOTAL CALIBRATIONS:", len(results))
print("FRAMES:", scene.frame_end)
print("FPS:", scene.render.fps)

print("\nTOP 10 HAND ELEVATION RESULTS")

for item in ranked[:10]:

    print(
        item["joint"],
        item["axis"],
        item["requested_angle"],
        "APPLIED:", item["applied_angle"],
        "DX:", item["delta_x"],
        "DY:", item["delta_y"],
        "DZ:", item["delta_z"]
    )

print("\nREPORT:", report_path)
print("OUTPUT:", blend_path)

print("TOONFORGE GESTURE CALIBRATION SUCCESS")

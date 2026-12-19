
import bpy
import math
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "outputs/production/production_conversation.blend"

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene

keywords = (
    "shoulder",
    "elbow",
    "wrist",
    "forearm",
    "upper_arm",
    "hand"
)

objects = [
    obj for obj in scene.objects
    if any(
        word in obj.name.lower()
        for word in keywords
    )
]

if not objects:
    raise RuntimeError("No arm objects found")

samples = {
    obj.name: {
        "rotation": [],
        "position": []
    }
    for obj in objects
}

print("=" * 60)
print("TOONFORGE PRODUCTION GESTURE DIAGNOSTICS")
print("=" * 60)

print("FRAMES:", scene.frame_end)
print("ARM OBJECTS:", len(objects))

for frame in range(
    scene.frame_start,
    scene.frame_end + 1
):

    scene.frame_set(frame)
    bpy.context.view_layer.update()

    for obj in objects:

        samples[obj.name]["rotation"].append(
            tuple(obj.rotation_euler)
        )

        samples[obj.name]["position"].append(
            tuple(obj.matrix_world.translation)
        )

report = {}

for obj in objects:

    rotations = samples[obj.name]["rotation"]
    positions = samples[obj.name]["position"]

    rotation_range = [
        math.degrees(
            max(r[axis] for r in rotations)
            - min(r[axis] for r in rotations)
        )
        for axis in range(3)
    ]

    position_range = [
        max(p[axis] for p in positions)
        - min(p[axis] for p in positions)
        for axis in range(3)
    ]

    maximum_displacement = max(
        math.dist(positions[0], p)
        for p in positions
    )

    report[obj.name] = {
        "type": obj.type,
        "parent": (
            obj.parent.name
            if obj.parent else None
        ),
        "rotation_range_degrees": rotation_range,
        "position_range": position_range,
        "maximum_displacement": maximum_displacement,
        "has_animation": bool(
            obj.animation_data
            and obj.animation_data.action
        )
    }

    print("-" * 60)
    print("OBJECT:", obj.name)
    print("TYPE:", obj.type)
    print("PARENT:", report[obj.name]["parent"])

    print(
        "ROTATION DEGREES:",
        [round(v, 4) for v in rotation_range]
    )

    print(
        "MAX DISPLACEMENT:",
        round(maximum_displacement, 6)
    )

    print(
        "ANIMATED:",
        report[obj.name]["has_animation"]
    )

destination = (
    ROOT / "outputs/production/"
    "gesture_diagnostic_report.json"
)

destination.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

scene.frame_set(scene.frame_start)

print("=" * 60)
print("TOTAL OBJECTS:", len(objects))
print("REPORT:", destination)
print("TOONFORGE GESTURE DIAGNOSTICS SUCCESS")

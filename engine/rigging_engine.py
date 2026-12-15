
import bpy
from pathlib import Path
from mathutils import Vector

# ===================================
# CONFIGURATION
# ===================================

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "assets/characters/character_01.blend"
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs"

ASSETS.mkdir(parents=True, exist_ok=True)
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene

# ===================================
# CREATE ARMATURE
# ===================================

bpy.ops.object.select_all(action="DESELECT")

armature_data = bpy.data.armatures.new(
    "ToonForge_Skeleton"
)

rig = bpy.data.objects.new(
    "ToonForge_Rig",
    armature_data
)

scene.collection.objects.link(rig)

bpy.context.view_layer.objects.active = rig
rig.select_set(True)

rig.show_in_front = True
armature_data.display_type = "OCTAHEDRAL"

bpy.ops.object.mode_set(mode="EDIT")


def create_bone(name, head, tail, parent=None,
                connected=False):

    bone = armature_data.edit_bones.new(name)

    bone.head = head
    bone.tail = tail

    if parent:
        bone.parent = armature_data.edit_bones[parent]
        bone.use_connect = connected

    return bone


# ===================================
# BODY BONES
# ===================================

create_bone(
    "Root",
    (0, 0, 0),
    (0, 0, 0.4)
)

create_bone(
    "Pelvis",
    (0, 0, 1.35),
    (0, 0, 1.65),
    "Root"
)

create_bone(
    "Spine",
    (0, 0, 1.65),
    (0, 0, 2.3),
    "Pelvis",
    True
)

create_bone(
    "Neck",
    (0, 0, 2.3),
    (0, 0, 2.5),
    "Spine",
    True
)

create_bone(
    "Head",
    (0, 0, 2.5),
    (0, 0, 3.9),
    "Neck",
    True
)

# ===================================
# ARM AND LEG BONES
# ===================================

for side, sign in [("Left", -1), ("Right", 1)]:

    shoulder = (sign * 0.4, 0, 2.3)
    elbow = (sign * 0.85, 0, 1.85)
    wrist = (sign * 0.7, 0, 1.45)

    hip = (sign * 0.24, 0, 1.35)
    knee = (sign * 0.24, -0.06, 0.8)
    ankle = (sign * 0.24, 0, 0.25)

    create_bone(
        f"{side}_Shoulder",
        (0, 0, 2.3),
        shoulder,
        "Spine",
        True
    )

    create_bone(
        f"{side}_Upper_Arm",
        shoulder,
        elbow,
        f"{side}_Shoulder",
        True
    )

    create_bone(
        f"{side}_Forearm",
        elbow,
        wrist,
        f"{side}_Upper_Arm",
        True
    )

    create_bone(
        f"{side}_Hand",
        wrist,
        (sign * 0.7, 0, 1.25),
        f"{side}_Forearm",
        True
    )

    create_bone(
        f"{side}_Thigh",
        hip,
        knee,
        "Pelvis"
    )

    create_bone(
        f"{side}_Shin",
        knee,
        ankle,
        f"{side}_Thigh",
        True
    )

    create_bone(
        f"{side}_Foot",
        ankle,
        (sign * 0.24, -0.3, 0.15),
        f"{side}_Shin",
        True
    )

bpy.ops.object.mode_set(mode="OBJECT")

bpy.context.view_layer.update()

# ===================================
# ATTACH CHARACTER MESHES
# ===================================


def bind_object(object_name, bone_name):

    obj = bpy.data.objects.get(object_name)

    if obj is None:
        raise RuntimeError(
            f"Object not found: {object_name}"
        )

    bpy.context.view_layer.update()

    world = obj.matrix_world.copy()

    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name

    bpy.context.view_layer.update()

    obj.matrix_world = world

    print(f"Bound {object_name} -> {bone_name}")


# Head and facial features

for obj in list(scene.objects):

    if obj.type != "MESH":
        continue

    if any(word in obj.name.lower() for word in (
        "head", "eye", "pupil", "mouth", "tongue"
    )):
        bind_object(obj.name, "Head")


bind_object("Body", "Spine")
bind_object("Body_Outline", "Spine")


for side in ("Left", "Right"):

    bind_object(
        f"{side}_Upper_Arm",
        f"{side}_Upper_Arm"
    )

    bind_object(
        f"{side}_Forearm",
        f"{side}_Forearm"
    )

    bind_object(
        f"{side}_Hand",
        f"{side}_Hand"
    )

    bind_object(
        f"{side}_Leg",
        f"{side}_Thigh"
    )

    bind_object(
        f"{side}_Shoe",
        f"{side}_Foot"
    )


# ===================================
# SAVE RIGGED CHARACTER
# ===================================

bpy.ops.object.select_all(action="DESELECT")

rig.select_set(True)
bpy.context.view_layer.objects.active = rig

destination = ASSETS / "character_rigged.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("=" * 50)
print("TOONFORGE SKELETAL RIG CREATED")
print("Total bones:", len(armature_data.bones))
print("Saved:", destination)
print("=" * 50)

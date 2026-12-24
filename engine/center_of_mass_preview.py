import bpy
import sys
import os

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from full_body_standing_engine import FullBodyStandingEngine
from center_of_mass_engine import CenterOfMassEngine


OUTPUT = ROOT / "outputs" / "dynamic_balance"

OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actor = load_character(
    scene,
    "A",
    "student_01"
)

assemble_full_body(scene, actor)

standing = FullBodyStandingEngine(actor)

standing.apply(
    strength=1.0,
    direction=0.0
)

engine = CenterOfMassEngine(actor)

result = engine.evaluate()

print("=" * 60)
print("CENTER OF MASS SEGMENTS")
print("=" * 60)

for segment in result["segments"]:

    print(
        segment["name"],
        "MASS:", segment["mass"],
        "CENTER:", tuple(
            round(v, 4)
            for v in segment["center"]
        )
    )

bpy.ops.mesh.primitive_uv_sphere_add(
    radius=0.075,
    location=result["world_center"]
)

marker = bpy.context.object

marker.name = "TF_Center_Of_Mass"

material = bpy.data.materials.new(
    "TF_Balance_Marker"
)

material.diffuse_color = (
    1.0, 0.45, 0.02, 1.0
)

marker.data.materials.append(material)

marker.show_in_front = True

for obj in scene.objects:

    if obj.type == "EMPTY":
        obj.hide_set(True)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.shading.color_type = (
                "MATERIAL"
            )

print("=" * 60)
print("CENTER OF MASS SUMMARY")
print("=" * 60)

for key, value in result.items():

    if key != "segments":
        print(key.upper() + ":", value)

path = OUTPUT / "center_of_mass_preview.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(path)
)

print("OUTPUT:", path)
print("CENTER OF MASS PREVIEW SUCCESS")

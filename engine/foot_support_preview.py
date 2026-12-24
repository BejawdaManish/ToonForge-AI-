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
from foot_support_engine import FootSupportEngine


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

mass_engine = CenterOfMassEngine(actor)

mass = mass_engine.evaluate()

support_engine = FootSupportEngine(actor)

result = support_engine.evaluate(
    mass["ground_projection"]
)

polygon = result["polygon"]

ground = result["ground_height"]

mesh = bpy.data.meshes.new(
    "TF_Support_Region_Mesh"
)

mesh.from_pydata(
    [
        (x, y, ground + 0.005)
        for x, y in polygon
    ],
    [],
    [tuple(range(len(polygon)))]
)

mesh.update()

region = bpy.data.objects.new(
    "TF_Support_Region",
    mesh
)

scene.collection.objects.link(region)

green = bpy.data.materials.new(
    "TF_Support_Green"
)

green.diffuse_color = (
    0.05, 0.8, 0.15, 1.0
)

region.data.materials.append(green)

orange = bpy.data.materials.new(
    "TF_Mass_Orange"
)

orange.diffuse_color = (
    1.0, 0.45, 0.02, 1.0
)

bpy.ops.mesh.primitive_uv_sphere_add(
    radius=0.075,
    location=mass["world_center"]
)

marker = bpy.context.object
marker.name = "TF_Center_Of_Mass"
marker.data.materials.append(orange)
marker.show_in_front = True

x, y = mass["ground_projection"]

bpy.ops.mesh.primitive_uv_sphere_add(
    radius=0.045,
    location=(x, y, ground + 0.045)
)

marker = bpy.context.object
marker.name = "TF_Ground_Projection"
marker.data.materials.append(orange)
marker.show_in_front = True

curve = bpy.data.curves.new(
    "TF_Gravity_Line",
    type="CURVE"
)

curve.dimensions = "3D"
curve.bevel_depth = 0.012

spline = curve.splines.new("POLY")
spline.points.add(1)

spline.points[0].co = (
    *mass["world_center"], 1.0
)

spline.points[1].co = (
    x, y, ground + 0.045, 1.0
)

line = bpy.data.objects.new(
    "TF_Gravity_Line",
    curve
)

scene.collection.objects.link(line)

line.data.materials.append(orange)
line.show_in_front = True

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
print("FOOT SUPPORT REGION SUMMARY")
print("=" * 60)

for key, value in result.items():

    if key != "polygon":
        print(key.upper() + ":", value)

outside = (
    max(p[0] for p in polygon) + 0.5,
    y
)

outside_result = support_engine.evaluate(outside)

assert result["contact_count"] == 2
assert result["support_area"] > 0
assert result["stable"]
assert not outside_result["stable"]

print("NEUTRAL BALANCE: PASSED")
print("OUTSIDE PROJECTION DETECTION: PASSED")

path = OUTPUT / "foot_support_preview.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(path)
)

print("OUTPUT:", path)
print("FOOT SUPPORT PREVIEW SUCCESS")

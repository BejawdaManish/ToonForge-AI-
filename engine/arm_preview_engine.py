import bpy
import sys
import math

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from arm_geometry_engine import create_arm_mesh

OUTPUT = ROOT / "outputs/arm_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)

PROFILES = {
    "standard": 1.00,
    "athletic": 1.15,
    "slim": 0.85,
}


def material(name, color):

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.55

    return mat


def aim(obj, target):

    direction = Vector(target) - obj.location

    obj.rotation_euler = direction.to_track_quat(
        "-Z", "Y"
    ).to_euler()


def light(name, location, energy, size):

    bpy.ops.object.light_add(
        type="AREA",
        location=location
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.energy = energy
    obj.data.size = size

    aim(obj, (0, 0, 0.73))


def render_profile(profile, thickness):

    bpy.ops.wm.read_factory_settings(use_empty=True)

    sleeve = material("Sleeve", (0.06, 0.32, 0.65))
    skin = material("Skin", (0.65, 0.39, 0.23))

    upper = create_arm_mesh(
        "Upper_Arm",
        "upper_arm",
        material=sleeve,
        length=0.65,
        radius=0.18,
        thickness=thickness
    )

    upper.location = (0, 0, 1.30)
    upper.rotation_euler.x = math.pi

    forearm = create_arm_mesh(
        "Forearm",
        "forearm",
        material=skin,
        length=0.55,
        radius=0.135,
        thickness=thickness
    )

    forearm.location = (0, 0, 0.70)
    forearm.rotation_euler.x = math.pi

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("PreviewWorld")
    world.use_nodes = True

    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (
        0.16, 0.16, 0.16, 1
    )
    background.inputs["Strength"].default_value = 0.5

    scene.world = world

    light("Key", (3, -4, 4), 450, 3)
    light("Fill", (-3, -2, 2), 200, 3)
    light("Rim", (0, 3, 3), 300, 2)

    bpy.ops.object.camera_add(location=(0, -4, 0.75))

    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.65
    scene.camera = camera

    views = {
        "front": (0, -4, 0.75),
        "three_quarter": (3, -4, 0.95),
    }

    for view, location in views.items():

        camera.location = location
        aim(camera, (0, 0, 0.73))

        destination = OUTPUT / f"{profile}_{view}.png"

        scene.render.filepath = str(destination)

        bpy.ops.render.render(write_still=True)

        if not destination.is_file():
            raise RuntimeError(f"Missing preview: {destination}")

    print("PROFILE:", profile)
    print("UPPER ARM VERTICES:", len(upper.data.vertices))
    print("FOREARM VERTICES:", len(forearm.data.vertices))
    print("STATUS: PASSED")


def main():

    passed = 0

    for profile, thickness in PROFILES.items():

        render_profile(profile, thickness)
        passed += 1

    print("=" * 60)
    print("TOONFORGE ARM PREVIEW SUMMARY")
    print("=" * 60)
    print("TOTAL PROFILES:", len(PROFILES))
    print("PASSED:", passed)
    print("FAILED:", len(PROFILES) - passed)
    print("TOONFORGE ARM PREVIEW SUCCESS")


if __name__ == "__main__":
    main()

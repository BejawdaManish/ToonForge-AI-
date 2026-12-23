import bpy
import sys
import math

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from body_profile_engine import (
    BODY_PROFILES,
    get_body_profile,
)

from torso_geometry_engine import create_torso_mesh


OUTPUT = ROOT / "outputs/torso_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)


def aim_at(obj, target):

    direction = Vector(target) - obj.location

    obj.rotation_euler = direction.to_track_quat(
        "-Z", "Y"
    ).to_euler()


def create_material(name, color):

    material = bpy.data.materials.new(name)
    material.use_nodes = True

    shader = material.node_tree.nodes.get(
        "Principled BSDF"
    )

    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.65

    return material


def create_light(name, location, energy, size):

    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size

    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)

    obj.location = location

    aim_at(obj, (0, 0, 1.9))


def setup_scene():

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100

    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("PreviewWorld")
    world.use_nodes = True

    world.node_tree.nodes["Background"].inputs[
        "Color"
    ].default_value = (0.12, 0.12, 0.12, 1)

    world.node_tree.nodes["Background"].inputs[
        "Strength"
    ].default_value = 0.5

    scene.world = world

    camera_data = bpy.data.cameras.new("PreviewCamera")
    camera = bpy.data.objects.new(
        "PreviewCamera", camera_data
    )

    bpy.context.collection.objects.link(camera)

    camera.location = (0, -5, 2.05)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1.65

    aim_at(camera, (0, 0, 1.91))

    scene.camera = camera

    create_light("Key", (3, -4, 5), 350, 4)
    create_light("Fill", (-3, -2, 3), 180, 3)
    create_light("Rim", (0, 3, 4), 250, 3)

    return scene, camera


def main():

    passed = 0
    failed = 0

    for name in BODY_PROFILES:

        try:

            scene, camera = setup_scene()

            profile = get_body_profile(name)

            material = create_material(
                "TorsoMaterial",
                (0.08, 0.35, 0.65, 1)
            )

            torso = create_torso_mesh(
                "PreviewTorso",
                profile,
                material
            )

            for view, position in (
                ("front", (0, -5, 2.05)),
                ("three_quarter", (3, -4, 2.05)),
            ):

                camera.location = position

                aim_at(camera, (0, 0, 1.91))

                destination = OUTPUT / f"{name}_{view}.png"

                scene.render.filepath = str(destination)

                bpy.ops.render.render(write_still=True)

                if not destination.is_file():
                    raise RuntimeError("Missing preview")

            print("PROFILE:", name)
            print("VERTICES:", len(torso.data.vertices))
            print("FACES:", len(torso.data.polygons))
            print("STATUS: PASSED")

            passed += 1

        except Exception as error:

            failed += 1
            print("FAILED:", name, error)

    print("=" * 60)
    print("TOONFORGE TORSO PREVIEW SUMMARY")
    print("=" * 60)
    print("TOTAL PROFILES:", len(BODY_PROFILES))
    print("PASSED:", passed)
    print("FAILED:", failed)

    if failed:
        raise RuntimeError("Torso preview failed")

    print("TOONFORGE TORSO PREVIEW SUCCESS")


if __name__ == "__main__":
    main()

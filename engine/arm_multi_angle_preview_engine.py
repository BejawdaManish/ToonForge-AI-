import bpy
import math
import json
import hashlib

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "outputs/arm_fitting/upgraded"
OUTPUT = ROOT / "outputs/arm_fitting/multi_angle"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01",
)

ANGLES = {
    "front": 0,
    "three_quarter": 45,
    "side": 90,
    "back": 180,
}


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():

    report = {}
    total_images = 0

    for character in CHARACTERS:

        source = SOURCE / f"{character}.blend"

        if not source.is_file():
            raise RuntimeError(f"Missing: {source}")

        original_hash = checksum(source)

        bpy.ops.wm.open_mainfile(filepath=str(source))
        bpy.context.view_layer.update()

        scene = bpy.context.scene
        camera = scene.camera

        if camera is None:
            raise RuntimeError("Camera not found")

        original_position = camera.matrix_world.translation.copy()

        target = Vector((
            0,
            0,
            scene.objects["Body"].matrix_world.translation.z
        ))

        # Use the actual torso geometry center because
        # some characters have baked object transforms.

        body = scene.objects["Body"]

        points = [
            body.matrix_world @ v.co
            for v in body.data.vertices
        ]

        target = sum(points, Vector()) / len(points)

        radius = math.hypot(
            original_position.x - target.x,
            original_position.y - target.y
        )

        if radius < 0.001:
            raise RuntimeError("Invalid camera distance")

        camera_height = original_position.z

        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.render.resolution_x = 540
        scene.render.resolution_y = 960
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"

        destination = OUTPUT / character
        destination.mkdir(parents=True, exist_ok=True)

        report[character] = []

        for name, degrees in ANGLES.items():

            angle = math.radians(degrees)

            camera.location = (
                target.x + radius * math.sin(angle),
                target.y - radius * math.cos(angle),
                camera_height
            )

            direction = target - camera.location

            camera.rotation_euler = (
                direction.to_track_quat("-Z", "Y")
                .to_euler()
            )

            bpy.context.view_layer.update()

            image = destination / f"{name}.png"

            scene.render.filepath = str(image)

            bpy.ops.render.render(write_still=True)

            if not image.is_file():
                raise RuntimeError("Render missing")

            report[character].append({
                "angle": name,
                "degrees": degrees,
                "image": str(image),
                "status": "RENDERED"
            })

            total_images += 1

            print(
                character,
                name,
                "| STATUS: RENDERED"
            )

        if checksum(source) != original_hash:
            raise RuntimeError("Source asset changed")

        print("SOURCE ASSET: UNCHANGED")

    report_path = OUTPUT / "multi_angle_report.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("=" * 60)
    print("TOONFORGE MULTI-ANGLE PREVIEW SUMMARY")
    print("=" * 60)
    print("CHARACTERS:", len(CHARACTERS))
    print("ANGLES PER CHARACTER:", len(ANGLES))
    print("TOTAL IMAGES:", total_images)
    print("REPORT:", report_path)
    print("TOONFORGE MULTI-ANGLE PREVIEW SUCCESS")


if __name__ == "__main__":
    main()

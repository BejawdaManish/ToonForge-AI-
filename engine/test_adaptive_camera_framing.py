import bpy
import sys

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_camera_framing import adaptive_closeup

episode = ROOT / "outputs/episodes/005"

source = episode / "scenes/classroom.blend"

output = ROOT / "outputs/phase12_camera_framing_v2"

if not source.is_file():
    raise FileNotFoundError(source)

output.mkdir(parents=True, exist_ok=False)

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene

scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = "PNG"

tests = [
    ("A", 45),
    ("B", 130)
]

for speaker, frame in tests:

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    camera = scene.objects[
        f"Production_Close_{speaker}"
    ]

    scene.camera = camera

    original_location = camera.location.copy()
    original_rotation = camera.rotation_euler.copy()
    original_scale = camera.data.ortho_scale

    scene.render.filepath = str(
        output / f"{speaker}_before.png"
    )

    bpy.ops.render.render(write_still=True)

    adaptive_closeup(scene, speaker)

    scene.render.filepath = str(
        output / f"{speaker}_after.png"
    )

    bpy.ops.render.render(write_still=True)

    camera.location = original_location
    camera.rotation_euler = original_rotation
    camera.data.ortho_scale = original_scale

print("=" * 60)
print("TOTAL CHARACTERS: 2")
print("COMPARISON IMAGES: 4")
print("PRODUCTION FILES MODIFIED: 0")
print("OUTPUT:", output)
print("TOONFORGE ADAPTIVE FRAMING PREVIEW SUCCESS")

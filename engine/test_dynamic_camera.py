import bpy
import sys
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_camera_framing import adaptive_closeup
from dynamic_camera_engine import apply_camera_push_in

source = ROOT / "outputs/episodes/005/scenes/classroom.blend"

output = ROOT / "outputs/phase12_dynamic_camera"

output.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene

for marker in list(scene.timeline_markers):
    if marker.camera:
        scene.timeline_markers.remove(marker)

scene.frame_set(455)

bpy.context.view_layer.update()

camera = adaptive_closeup(scene, "B")

scene.camera = camera

report = apply_camera_push_in(
    camera,
    start_frame=455,
    end_frame=565,
    strength=0.08
)

previous = None
checks = 0

for frame in range(455, 566):

    scene.frame_set(frame)

    scale = camera.data.ortho_scale

    assert math.isfinite(scale)
    assert scale > 0

    if previous is not None:
        assert scale <= previous + 0.00001

    previous = scale

    checks += 1

scene.frame_set(455)

assert abs(
    camera.data.ortho_scale
    - report["initial_scale"]
) < 0.0001

scene.frame_set(565)

assert abs(
    camera.data.ortho_scale
    - report["final_scale"]
) < 0.0001

scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = "PNG"

for name, frame in [
    ("zoom_start", 455),
    ("zoom_middle", 510),
    ("zoom_end", 565)
]:

    scene.frame_set(frame)

    scene.render.filepath = str(
        output / f"{name}.png"
    )

    bpy.ops.render.render(write_still=True)

    print(
        "PREVIEW:", name,
        "SCALE:", camera.data.ortho_scale
    )

print("=" * 60)
print("FRAME CHECKS:", checks)
print("ZOOM STRENGTH: 8%")
print("PREVIEW IMAGES: 3")
print("FAILED: 0")
print("PRODUCTION FILES MODIFIED: 0")
print("TOONFORGE DYNAMIC CAMERA SUCCESS")

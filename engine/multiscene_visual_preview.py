import bpy
import sys
import os
import json

from pathlib import Path
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_camera_framing import adaptive_closeup

from production_environment_engine import build_environment
from multiscene_story_structure import validate_multiscene_story
from production_cinematic_lighting_engine import (
    ProductionCinematicLightingEngine,
)

os.environ["TOONFORGE_DETAILED_ENVIRONMENT"] = "1"

source = (
    ROOT / "outputs" / "episodes" / "20"
    / "animation" / "cinematic_conversation.blend"
)

output = ROOT / "outputs" / "multiscene" / "visual_previews"

output.mkdir(parents=True, exist_ok=True)

story_path = (
    ROOT / "outputs" / "multiscene"
    / "manual_multiscene_story.json"
)

story = json.loads(
    story_path.read_text(encoding="utf-8-sig")
)

validate_multiscene_story(story)

if not source.is_file():
    raise FileNotFoundError(source)

reports = []

for entry in story["scenes"]:

    environment = entry["environment"]
    scene_id = entry["id"]

    print("=" * 60)
    print("BUILDING SCENE:", scene_id)
    print("ENVIRONMENT:", environment)
    print("=" * 60)

    bpy.ops.wm.open_mainfile(filepath=str(source))

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    build_environment(scene, environment)

    lighting = ProductionCinematicLightingEngine.apply(
        scene,
        environment,
    )

    preview_cast_mapping = {
        "A": "B",
        "B": "A",
    }

    active_speakers = {
        preview_cast_mapping[speaker]
        for speaker in entry["characters"]
    }

    for obj in scene.objects:

        for speaker in ("A", "B"):

            if obj.name.startswith(speaker + "__"):

                if speaker not in active_speakers:
                    obj.hide_render = True

    if environment in ("street", "park"):

        world = bpy.data.worlds.new(
            "ToonForge_Outdoor_Sky"
        )

        scene.world = world

        world.use_nodes = True

        background = world.node_tree.nodes.get(
            "Background"
        )

        background.inputs["Color"].default_value = (
            0.20, 0.48, 0.85, 1.0
        )

        background.inputs["Strength"].default_value = 0.8

        scene.render.film_transparent = False

    scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100

    bpy.context.view_layer.update()

    # Geometry-aware cinematic framing

    depsgraph = bpy.context.evaluated_depsgraph_get()

    heads = []

    for speaker in sorted(active_speakers):

        head = scene.objects.get(f"{speaker}__Head")

        if head is None:
            raise RuntimeError(f"Missing character head: {speaker}")

        evaluated = head.evaluated_get(depsgraph)

        points = [
            evaluated.matrix_world @ Vector(corner)
            for corner in evaluated.bound_box
        ]

        minimum = Vector((
            min(p.x for p in points),
            min(p.y for p in points),
            min(p.z for p in points)
        ))

        maximum = Vector((
            max(p.x for p in points),
            max(p.y for p in points),
            max(p.z for p in points)
        ))

        center = (minimum + maximum) / 2

        heads.append(center)

        print("EVALUATED HEAD CENTER:", speaker, tuple(center))

    center = sum(heads, Vector((0, 0, 0))) / len(heads)

    base_camera = scene.objects["Production_Wide"]

    camera = base_camera.copy()
    camera.data = base_camera.data.copy()

    scene.collection.objects.link(camera)

    camera.animation_data_clear()
    camera.data.animation_data_clear()

    camera.data.shift_x = 0
    camera.data.shift_y = 0

    camera.data.type = "ORTHO"

    target = center.copy()

    if environment == "bedroom":

        target.z *= 0.80

        camera.location = target + Vector(
            (0.35, -8.0, 1.6)
        )

        camera.data.ortho_scale = 5.8

    elif environment == "street":

        target.z *= 0.65

        camera.location = target + Vector(
            (1.8, -9.0, 2.0)
        )

        camera.data.ortho_scale = 7.0

    else:

        target.z *= 0.65

        camera.location = target + Vector(
            (0, -9.0, 3.5)
        )

        camera.data.ortho_scale = (
            base_camera.data.ortho_scale * 0.95
        )

    camera.rotation_euler = (
        target - camera.location
    ).to_track_quat("-Z", "Y").to_euler()

    if camera.location.z <= 0:
        raise RuntimeError("Unsafe camera elevation")

    print("CAMERA TARGET:", tuple(target))
    print("CAMERA LOCATION:", tuple(camera.location))
    print("CAMERA SCALE:", camera.data.ortho_scale)

    camera.name = f"Preview_Cinematic_{environment}"

    for marker in list(scene.timeline_markers):

        if marker.camera:
            scene.timeline_markers.remove(marker)

    scene.camera = camera

    bpy.context.view_layer.update()

    print("SCENE CAMERA:", camera.name)
    print("CAMERA TYPE:", camera.data.type)

    scene.render.use_freestyle = True
    scene.render.line_thickness = 1.0

    for layer in scene.view_layers:

        layer.use_freestyle = True

        settings = layer.freestyle_settings

        if not settings.linesets:
            settings.linesets.new("Cartoon_Outlines")

        for lineset in settings.linesets:

            if lineset.linestyle is None:

                lineset.linestyle = bpy.data.linestyles.new(
                    name="ToonForge_Cartoon_Outline"
                )

            lineset.select_silhouette = True
            lineset.select_border = True
            lineset.select_crease = False
            lineset.select_external_contour = True

            if lineset.linestyle:

                lineset.linestyle.color = (
                    0.015, 0.012, 0.012
                )

                lineset.linestyle.thickness = 1.25

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25
    scene.view_settings.gamma = 1.0

    scene.render.image_settings.file_format = "PNG"

    image_path = output / f"{environment}_preview.png"

    blend_path = output / f"{scene_id}_{environment}.blend"

    scene.render.filepath = str(image_path)

    bpy.context.preferences.filepaths.save_version = 0

    bpy.ops.wm.save_as_mainfile(
        filepath=str(blend_path)
    )

    bpy.ops.render.render(write_still=True)

    if not image_path.is_file():
        raise RuntimeError("Preview render failed")

    room_objects = [
        obj for obj in scene.objects
        if obj.name.startswith("Room_")
        and obj.type == "MESH"
    ]

    report = {
        "scene": scene_id,
        "environment": environment,
        "characters": entry["characters"],
        "environment_objects": len(room_objects),
        "lighting_enabled": lighting["enabled"],
        "preview": str(image_path),
        "blend": str(blend_path),
        "status": "PASSED",
    }

    reports.append(report)

    print("ENVIRONMENT OBJECTS:", len(room_objects))
    print("PREVIEW:", image_path)
    print("SCENE BUILD SUCCESS")

report_path = output / "visual_preview_report.json"

report_path.write_text(
    json.dumps(reports, indent=4),
    encoding="utf-8",
)

print("=" * 60)
print("MULTI-ENVIRONMENT VISUAL PREVIEW SUMMARY")
print("=" * 60)

for report in reports:

    print(
        report["scene"],
        report["environment"],
        report["status"],
    )

print("TOTAL PREVIEWS:", len(reports))
print("REPORT:", report_path)
print("MULTI-ENVIRONMENT VISUAL PREVIEW SUCCESS")
print("=" * 60)

import bpy
import sys
import json
import argparse

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from production_config import (
    ProductionConfig,
    ENVIRONMENTS
)

from production_environment_engine import (
    build_environment
)


from detailed_environment_config import DetailedEnvironmentConfig


from production_intelligent_placement_engine import (
    ProductionIntelligentPlacementEngine
)


from automatic_decorative_placement_engine import (
    AutomaticDecorativePlacementEngine
)


from production_advanced_material_engine import (
    ProductionAdvancedMaterialEngine
)


from production_cinematic_lighting_engine import (
    ProductionCinematicLightingEngine
)


def run_environment(config):

    config.prepare()

    source = (
        config.animation /
        "cinematic_conversation.blend"
    )

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    environment = story["environment"]

    if environment not in ENVIRONMENTS:
        raise ValueError("Unsupported environment")

    destination = (
        config.scenes / f"{environment}.blend"
    )

    report_path = (
        config.reports / "environment_report.json"
    )

    report_path.unlink(missing_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(source))

    scene = bpy.context.scene

    if scene.get("toonforge_episode") != config.episode_id:
        raise RuntimeError("Episode mismatch")

    scene.frame_set(scene.frame_start)

    original_frames = (
        scene.frame_start,
        scene.frame_end
    )

    original_markers = sorted(
        (m.frame, m.camera.name)
        for m in scene.timeline_markers
        if m.camera
    )

    original_controllers = {
        obj.name for obj in scene.objects
        if obj.type == "EMPTY"
    }

    detailed_enabled = DetailedEnvironmentConfig.enabled()

    build_environment(scene, environment)

    # Outdoor sky for multi-scene production.
    if (
        story.get("scene_mode") is True
        and environment in ("street", "park")
    ):

        world = bpy.data.worlds.new(
            f"Production_{environment}_Sky"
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

        print("OUTDOOR SKY CONFIGURATION: ENABLED")


    print("DETAILED ENVIRONMENT ENABLED:", detailed_enabled)

    scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = config.resolution[0]
    scene.render.resolution_y = config.resolution[1]
    scene.render.resolution_percentage = 100

    placement_report = (
        ProductionIntelligentPlacementEngine.apply(
            scene, environment
        )
    )

    print(
        "INTELLIGENT PLACEMENT ENABLED:",
        placement_report["enabled"]
    )

    print(
        "INTELLIGENT PLACEMENT STATUS:",
        placement_report["reason"]
    )


    decorative_report = {
        "enabled": False,
        "reason": "intelligent_placement_disabled",
        "placement": None
    }

    if placement_report["enabled"]:

        decorative_report = {
            "enabled": True,
            "reason": "enabled",
            "placement": (
                AutomaticDecorativePlacementEngine.populate(
                    scene, environment
                )
            )
        }

    print(
        "DECORATIVE PLACEMENT ENABLED:",
        decorative_report["enabled"]
    )

    if decorative_report["enabled"]:

        print(
            "DECORATIVE PROPS PLACED:",
            decorative_report["placement"]["placed_props"]
        )

        print(
            "DECORATIVE PROPS SKIPPED:",
            decorative_report["placement"]["skipped_props"]
        )

    material_report = (
        ProductionAdvancedMaterialEngine.apply(scene)
    )

    print(
        "ADVANCED MATERIALS ENABLED:",
        material_report["enabled"]
    )

    print(
        "PROCEDURAL TEXTURES ENABLED:",
        material_report["textures_enabled"]
    )

    if material_report["enabled"]:

        enhancement = material_report["enhancement"]

        print(
            "ENHANCED MATERIALS:",
            enhancement["enhanced_materials"]
        )

        print(
            "TEXTURED MATERIALS:",
            enhancement["textured_materials"]
        )

        print(
            "PROTECTED MATERIALS:",
            enhancement["protected_materials"]
        )

    lighting_report = (
        ProductionCinematicLightingEngine.apply(
            scene,
            environment
        )
    )

    print(
        "CINEMATIC LIGHTING ENABLED:",
        lighting_report["enabled"]
    )

    if lighting_report["enabled"]:

        print(
            "LIGHTING MOOD:",
            lighting_report["settings"]["mood"]
        )

        print(
            "CHARACTER SEPARATION:",
            lighting_report["settings"]["separation"]
        )

        print(
            "GPU LIGHTING PROFILE:",
            lighting_report["gpu"]["gpu_profile"]
        )

        print(
            "LIGHTING POWER:",
            lighting_report["lighting"]["total_energy"]
        )

        print(
            "RENDER SAMPLES:",
            lighting_report["gpu"]["render_samples"]
        )

    # Character cel shading
    cel_materials = {}

    for obj in scene.objects:

        if obj.type != "MESH":
            continue

        if not obj.name.startswith(("A__", "B__")):
            continue

        for slot in obj.material_slots:

            material = slot.material

            if material is None or not material.use_nodes:
                continue

            name = material.name.lower()

            if not any(token in name for token in (
                "skin", "hair", "outfit"
            )):
                continue

            if material.name in cel_materials:
                slot.material = cel_materials[material.name]
                continue

            original_name = material.name
            toon = material.copy()
            toon.name = original_name + "_Cel"

            nodes = toon.node_tree.nodes
            links = toon.node_tree.links

            principled = next(
                (n for n in nodes
                 if n.type == "BSDF_PRINCIPLED"),
                None
            )

            if principled is None:
                bpy.data.materials.remove(toon)
                continue

            base = tuple(
                principled.inputs["Base Color"].default_value
            )

            nodes.clear()

            diffuse = nodes.new("ShaderNodeBsdfDiffuse")
            diffuse.inputs["Color"].default_value = (
                0.8, 0.8, 0.8, 1.0
            )

            shader_rgb = nodes.new("ShaderNodeShaderToRGB")
            ramp = nodes.new("ShaderNodeValToRGB")
            emission = nodes.new("ShaderNodeEmission")
            output = nodes.new("ShaderNodeOutputMaterial")

            ramp.color_ramp.interpolation = "CONSTANT"

            def shade(factor):
                return tuple(
                    min(1.0, c * factor)
                    for c in base[:3]
                ) + (1.0,)

            elements = ramp.color_ramp.elements

            elements[0].position = 0.0
            elements[0].color = shade(0.58)

            elements[1].position = 0.72
            elements[1].color = shade(1.10)

            middle = elements.new(0.32)
            middle.color = shade(0.85)

            links.new(
                diffuse.outputs["BSDF"],
                shader_rgb.inputs["Shader"]
            )

            links.new(
                shader_rgb.outputs["Color"],
                ramp.inputs["Fac"]
            )

            links.new(
                ramp.outputs["Color"],
                emission.inputs["Color"]
            )

            links.new(
                emission.outputs["Emission"],
                output.inputs["Surface"]
            )

            cel_materials[original_name] = toon
            slot.material = toon

    print("CEL SHADED MATERIALS:", len(cel_materials))

    # Stylized cartoon visual presentation
    scene.render.use_freestyle = True
    scene.render.line_thickness = 1.0

    for layer in scene.view_layers:

        layer.use_freestyle = True

        settings = layer.freestyle_settings

        if len(settings.linesets) == 0:
            settings.linesets.new("Cartoon_Outlines")

        for lineset in settings.linesets:

            lineset.select_silhouette = True
            lineset.select_border = True
            lineset.select_crease = False
            lineset.select_edge_mark = False
            lineset.select_material_boundary = False
            lineset.select_external_contour = True

            if lineset.linestyle is None:

                style = bpy.data.linestyles.get(
                    "ToonForge_Cartoon_Outline"
                )

                if style is None:
                    style = bpy.data.linestyles.new(
                        "ToonForge_Cartoon_Outline"
                    )

                lineset.linestyle = style

            style = lineset.linestyle

            style.color = (0.015, 0.012, 0.012)
            style.alpha = 0.95
            style.thickness = 2.0

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25
    scene.view_settings.gamma = 1.0

    print("CARTOON OUTLINES ENABLED")
    print("CARTOON COLOR GRADING ENABLED")

    scene.render.image_settings.file_format = "PNG"

    scene.render.threads_mode = "FIXED"
    scene.render.threads = config.threads

    scene.render.filepath = str(
        config.frames / "frame_"
    )

    current_markers = sorted(
        (m.frame, m.camera.name)
        for m in scene.timeline_markers
        if m.camera
    )

    if original_markers != current_markers:
        raise RuntimeError("Camera markers changed")

    if original_frames != (
        scene.frame_start,
        scene.frame_end
    ):
        raise RuntimeError("Animation range changed")

    current_controllers = {
        obj.name for obj in scene.objects
        if obj.type == "EMPTY"
    }

    if not original_controllers.issubset(
        current_controllers
    ):
        raise RuntimeError("Missing controllers")

    room_objects = [
        obj for obj in scene.objects
        if obj.name.startswith("Room_")
        and obj.type == "MESH"
    ]

    lights = [
        obj for obj in scene.objects
        if obj.type == "LIGHT"
    ]

    if not room_objects:
        raise RuntimeError("Environment geometry missing")

    if len(lights) != 3:
        raise RuntimeError("Lighting setup failed")

    scene.frame_set(scene.frame_start)

    bpy.context.preferences.filepaths.save_version = 0

    bpy.ops.wm.save_as_mainfile(
        filepath=str(destination)
    )

    # Render three preview images.

    preview_frames = {
        "wide": scene.frame_start
    }

    for frame, camera in current_markers:

        if camera in (
            "Production_Close_A",
            "Production_Cinematic_Close_A",
            "Production_Cinematic_Reaction_A"
        ):
            preview_frames.setdefault("speaker_A", frame + 5)

        elif camera in (
            "Production_Close_B",
            "Production_Cinematic_Close_B",
            "Production_Cinematic_Reaction_B"
        ):
            preview_frames.setdefault("speaker_B", frame + 5)

    previews = {}

    for name, frame in preview_frames.items():

        scene.frame_set(frame)

        path = config.renders / f"preview_{name}.png"

        scene.render.filepath = str(path)

        bpy.ops.render.render(write_still=True)

        if not path.is_file():
            raise RuntimeError("Preview render failed")

        previews[name] = str(path)

    report = {
        "episode": config.episode_id,
        "environment": environment,
        "intelligent_placement": placement_report,
        "decorative_placement": decorative_report,
        "advanced_materials": material_report,
        "cinematic_lighting": lighting_report,
        "detailed_environment": {
            "enabled": detailed_enabled,
            "profile_version": 1 if detailed_enabled else None
        },
        "summary": {
            "environment_objects": len(room_objects),
            "lights": len(lights),
            "camera_markers": len(current_markers),
            "frames": scene.frame_end - scene.frame_start + 1,
            "controllers_preserved": len(original_controllers),
            "previews": len(previews),
            "resolution": list(config.resolution),
            "failed": 0
        },
        "blend": str(destination),
        "previews": previews
    }

    temporary = report_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(report_path)

    print("=" * 60)
    print("PRODUCTION ENVIRONMENT SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():
        print(key.upper(), ":", value)

    print("BLEND:", destination)
    print("REPORT:", report_path)
    print("TOONFORGE PRODUCTION ENVIRONMENT SUCCESS")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--episode", required=True)

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language
    )

    run_environment(config)


if __name__ == "__main__":
    main()
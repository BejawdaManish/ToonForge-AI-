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


OUTPUT = ROOT / "outputs" / "natural_standing" / "full_body"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = [
    path.stem
    for path in sorted(
        (ROOT / "assets" / "characters" / "templates").glob("*.blend")
    )
]

POSES = [
    (1,   0.0,  0.0),
    (30,  1.0,  1.0),
    (60,  1.0,  0.0),
    (90,  1.0, -1.0),
    (120, 0.0,  0.0)
]

passed = []
maximum_error = 0.0

for character in CHARACTERS:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(
        scene,
        "A",
        character
    )

    assemble_full_body(scene, actor)

    standing = FullBodyStandingEngine(actor)

    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 30

    print("=" * 60)
    print("STANDING CHARACTER:", character)
    print("PERSONALITY:", standing.upper.profile["personality"])

    character_error = 0.0

    for frame, strength, direction in POSES:

        scene.frame_set(frame)

        result = standing.apply(
            strength=strength,
            direction=direction
        )

        standing.keyframe(frame)

        error = result["maximum_ground_error"]

        character_error = max(
            character_error,
            error
        )

        print(
            "FRAME:", frame,
            "GROUND ERROR:", round(error, 6),
            "ROOT CORRECTION:",
            round(result["root_correction"], 6)
        )

    scene.frame_set(30)

    for obj in scene.objects:

        if obj.type == "EMPTY":
            obj.hide_set(True)

    destination = OUTPUT / f"{character}.blend"

    bpy.ops.wm.save_as_mainfile(
        filepath=str(destination)
    )

    maximum_error = max(
        maximum_error,
        character_error
    )

    passed.append(character)

    print("PREVIEW GENERATED:", character)
    print("MAX GROUND ERROR:", character_error)
    print("OUTPUT:", destination)

print("=" * 60)
print("FULL BODY STANDING PREVIEW SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(CHARACTERS))
print("GENERATED:", len(passed))
print("FRAMES PER CHARACTER:", 120)
print("TOTAL FRAMES:", len(passed) * 120)
print("MAXIMUM GROUND ERROR:", maximum_error)

print("FULL BODY STANDING PREVIEW SUCCESS")

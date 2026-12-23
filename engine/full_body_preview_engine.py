import bpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from full_body_assembly_engine import assemble_full_body

from multi_character_loader import load_character

OUTPUT = ROOT / "outputs" / "full_body" / "characters"

OUTPUT.mkdir(parents=True, exist_ok=True)

templates = sorted(
    (ROOT / "assets" / "characters" / "templates").glob("*.blend")
)

passed = []
failed = []

for template in templates:

    character = template.stem

    print("=" * 60)
    print("ASSEMBLING:", character)

    try:

        bpy.ops.wm.read_factory_settings(use_empty=True)

        scene = bpy.context.scene

        actor = load_character(
            scene,
            "A",
            character
        )

        assemble_full_body(scene, actor)

        destination = OUTPUT / f"{character}.blend"

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        passed.append(character)

        print("ASSEMBLY PASSED:", character)

    except Exception as exc:

        failed.append((character, str(exc)))

        print("ASSEMBLY FAILED:", character, str(exc))

print("=" * 60)
print("UNIVERSAL FULL BODY ASSEMBLY SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(templates))
print("PASSED:", len(passed))
print("FAILED:", len(failed))

for character, error in failed:
    print(character, error)

if failed:
    raise RuntimeError("Universal assembly incomplete")

print("UNIVERSAL FULL BODY ASSEMBLY SUCCESS")

import bpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/character_baseline"

OUTPUT.mkdir(parents=True, exist_ok=True)


def main():

    paths = sorted(ASSETS.glob("*.blend"))

    if not paths:
        raise RuntimeError("No character templates found")

    passed = 0
    failed = 0

    for path in paths:

        print("\nRENDERING:", path.stem)

        try:

            bpy.ops.wm.open_mainfile(filepath=str(path))

            scene = bpy.context.scene

            if scene.camera is None:
                raise RuntimeError("Camera missing")

            scene.render.engine = "BLENDER_EEVEE_NEXT"
            scene.render.resolution_x = 540
            scene.render.resolution_y = 960
            scene.render.resolution_percentage = 100

            scene.render.image_settings.file_format = "PNG"

            destination = OUTPUT / f"{path.stem}.png"

            scene.render.filepath = str(destination)

            bpy.ops.render.render(write_still=True)

            if not destination.is_file():
                raise RuntimeError("Preview not generated")

            passed += 1

            print("PREVIEW SAVED:", destination)

        except Exception as error:

            failed += 1
            print("FAILED:", path.stem, error)

    print("=" * 60)
    print("TOONFORGE BASELINE PREVIEW SUMMARY")
    print("=" * 60)
    print("TOTAL CHARACTERS:", len(paths))
    print("PASSED:", passed)
    print("FAILED:", failed)
    print("OUTPUT:", OUTPUT)

    if failed:
        raise RuntimeError("Baseline preview generation failed")

    print("TOONFORGE BASELINE PREVIEW SUCCESS")


if __name__ == "__main__":
    main()


import argparse
import subprocess
from pathlib import Path

from character_library_engine import load_library
from character_validator import validate_library
from character_registry_engine import build_registry
from character_cache_engine import check_cache, update_cache

ROOT = Path(__file__).resolve().parents[1]

TEMPLATE_ENGINE = (
    ROOT / "engine" / "character_template_engine.py"
)


# ===================================
# AUTOMATIC ASSET GENERATION
# ===================================

def generate_character(
    character_id,
    blender,
    force=False,
    preview=False
):

    if not validate_library():
        raise ValueError("Character validation failed")

    library = load_library()

    character = library.get(character_id)

    if character is None:
        raise ValueError(
            f"Character not found: {character_id}"
        )

    asset = Path(character["asset"])
    preview_path = Path(character["preview"])

    print("=" * 60)
    print("TOONFORGE CHARACTER ASSET ENGINE")
    print("=" * 60)

    print("CHARACTER:", character["name"])
    print("ID:", character_id)
    print("TEMPLATE:", character["template"])

    asset_available = (
        asset.is_file()
        and asset.stat().st_size > 0
    )

    preview_available = (
        preview_path.is_file()
        and preview_path.stat().st_size > 0
    )

    # Reuse existing asset
    cache_status = check_cache(character)

    print("CACHE STATUS:", cache_status)

    if (
        asset_available
        and cache_status == "VALID"
        and not force
        and (not preview or preview_available)
    ):

        print("STATUS: EXISTING ASSET REUSED")
        print("ASSET:", asset)
        print("BLENDER EXECUTION: SKIPPED")

        return asset

    # Generate missing or requested asset

    print("STATUS: GENERATING CHARACTER")

    command = [
        str(blender),
        "-b",
        "--python-exit-code",
        "1",
        "--python",
        str(TEMPLATE_ENGINE),
        "--",
        "--template",
        character["template"]
    ]

    if not preview:
        command.append("--no-preview")

    print("PREVIEW ENABLED:", preview)

    subprocess.run(
        command,
        cwd=ROOT,
        check=True
    )

    if not asset.is_file() or asset.stat().st_size == 0:

        raise RuntimeError(
            f"Character asset was not generated: {asset}"
        )

    if preview:

        if (
            not preview_path.is_file()
            or preview_path.stat().st_size == 0
        ):
            raise RuntimeError(
                "Character preview was not generated"
            )

    print("\nCHARACTER GENERATION SUCCESS")

    print("ASSET:", asset)

    print(
        "ASSET SIZE MB:",
        round(
            asset.stat().st_size / (1024 * 1024),
            2
        )
    )

    # Register generated asset fingerprint

    update_cache(character)

    # Refresh character registry

    build_registry()

    return asset

# ===================================
# COMMAND LINE INTERFACE
# ===================================

def main():

    parser = argparse.ArgumentParser(
        description="ToonForge Character Asset Engine"
    )

    parser.add_argument(
        "--character",
        required=True
    )

    parser.add_argument(
        "--blender",
        default="blender"
    )

    parser.add_argument(
        "--force",
        action="store_true"
    )

    parser.add_argument(
        "--preview",
        action="store_true"
    )

    args = parser.parse_args()

    generate_character(
        character_id=args.character,
        blender=args.blender,
        force=args.force,
        preview=args.preview
    )


if __name__ == "__main__":

    main()

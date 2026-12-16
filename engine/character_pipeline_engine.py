
import argparse
import json
import time
from pathlib import Path

from character_selection_engine import select_characters
from character_batch_engine import generate_batch
from character_library_engine import load_library
from character_cache_engine import check_cache


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs" / "character_pipeline"


# ===================================
# AUTOMATED CHARACTER PIPELINE
# ===================================

def prepare_characters(
    prompt,
    blender,
    limit=4,
    force=False,
    preview=False,
    dry_run=False
):

    start_time = time.perf_counter()

    print("=" * 60)
    print("TOONFORGE CHARACTER PIPELINE")
    print("=" * 60)

    print("PROMPT:", prompt)

    # Stage 1: Character selection

    print("\nSTAGE 1: CHARACTER SELECTION")

    selected = select_characters(
        prompt,
        limit
    )

    if not selected:
        raise ValueError(
            "No matching characters found"
        )

    character_ids = [
        character["id"]
        for character in selected
    ]

    for character in selected:

        print(
            character["speaker"],
            "->",
            character["name"]
        )

    # Stage 2: Asset preparation

    print("\nSTAGE 2: ASSET PREPARATION")

    results = generate_batch(
        character_ids=character_ids,
        blender=blender,
        force=force,
        preview=preview,
        dry_run=dry_run
    )

    if results["failed"]:
        raise RuntimeError(
            "Character asset preparation failed"
        )

    if dry_run:

        print(
            "TOONFORGE PIPELINE DRY RUN SUCCESS"
        )

        return results

    # Stage 3: Verify assets

    print("\nSTAGE 3: ASSET VERIFICATION")

    library = load_library()

    for character in selected:

        entry = library[character["id"]]

        asset = Path(entry["asset"])

        if not asset.is_file():

            raise FileNotFoundError(asset)

        status = check_cache(entry)

        if status != "VALID":

            raise RuntimeError(
                f"Invalid cache: {character['id']}"
            )

        character["cache_status"] = status

        character["asset_ready"] = True

        character["asset_size_mb"] = round(
            asset.stat().st_size / (1024 * 1024),
            2
        )

        print(
            "[READY]",
            character["id"],
            character["asset_size_mb"],
            "MB"
        )

    # Stage 4: Export cast manifest

    print("\nSTAGE 4: CAST MANIFEST EXPORT")

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = OUTPUT / "cast_manifest.json"

    elapsed = round(
        time.perf_counter() - start_time,
        3
    )

    manifest = {

        "project": "ToonForge-AI",

        "version": "1.0",

        "prompt": prompt,

        "total_characters": len(selected),

        "characters": selected,

        "statistics": {

            "generated": len(
                results["generated"]
            ),

            "reused": len(
                results["reused"]
            ),

            "failed": len(
                results["failed"]
            ),

            "execution_seconds": elapsed

        }

    }

    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(manifest, indent=4),
        encoding="utf-8"
    )

    temporary.replace(destination)

    print("\n" + "=" * 60)
    print("TOONFORGE CHARACTER PIPELINE SUCCESS")
    print("=" * 60)

    print("CHARACTERS:", len(selected))

    print(
        "GENERATED:",
        len(results["generated"])
    )

    print(
        "REUSED:",
        len(results["reused"])
    )

    print("EXECUTION TIME:", elapsed, "seconds")

    print("MANIFEST:", destination)

    print("=" * 60)

    return manifest


# ===================================
# COMMAND LINE INTERFACE
# ===================================

def main():

    parser = argparse.ArgumentParser(
        description="ToonForge Character Pipeline"
    )

    parser.add_argument(
        "--prompt",
        required=True
    )

    parser.add_argument(
        "--blender",
        default="blender"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=4
    )

    parser.add_argument(
        "--force",
        action="store_true"
    )

    parser.add_argument(
        "--preview",
        action="store_true"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    args = parser.parse_args()

    if not 1 <= args.limit <= 26:
        parser.error(
            "Limit must be between 1 and 26"
        )

    prepare_characters(
        prompt=args.prompt,
        blender=args.blender,
        limit=args.limit,
        force=args.force,
        preview=args.preview,
        dry_run=args.dry_run
    )


if __name__ == "__main__":

    main()


import argparse
import time
from pathlib import Path

from character_library_engine import load_library
from character_validator import validate_library
from character_asset_engine import generate_character
from character_cache_engine import check_cache
from character_registry_engine import build_registry


# ===================================
# BATCH CHARACTER GENERATION
# ===================================

def generate_batch(
    character_ids,
    blender,
    force=False,
    preview=False,
    dry_run=False
):

    if not validate_library():
        raise ValueError("Character validation failed")

    library = load_library()

    character_ids = list(dict.fromkeys(character_ids))

    unknown = [
        cid for cid in character_ids
        if cid not in library
    ]

    if unknown:
        raise ValueError(
            f"Unknown characters: {', '.join(unknown)}"
        )

    results = {
        "generated": [],
        "reused": [],
        "failed": [],
        "planned": []
    }

    start_time = time.perf_counter()

    print("=" * 60)
    print("TOONFORGE BATCH CHARACTER ENGINE")
    print("=" * 60)

    print("TOTAL REQUESTED:", len(character_ids))
    print("FORCE GENERATION:", force)
    print("PREVIEW ENABLED:", preview)
    print("DRY RUN:", dry_run)

    for index, character_id in enumerate(
        character_ids, start=1
    ):

        character = library[character_id]

        print("\n" + "-" * 60)

        print(
            f"[{index}/{len(character_ids)}] "
            f"{character['name']}"
        )

        character_start = time.perf_counter()

        try:

            cache_status = check_cache(character)

            preview_path = Path(
                character["preview"]
            )

            preview_available = (
                preview_path.is_file()
                and preview_path.stat().st_size > 0
            )

            reusable = (
                cache_status == "VALID"
                and not force
                and (
                    not preview
                    or preview_available
                )
            )

            print("CACHE STATUS:", cache_status)

            action = (
                "REUSE" if reusable
                else "GENERATE"
            )

            if dry_run:

                print("PLANNED ACTION:", action)

                results["planned"].append(
                    (character_id, action)
                )

                continue

            if reusable:

                results["reused"].append(
                    character_id
                )

                print("STATUS: REUSED")

            else:

                generate_character(
                    character_id=character_id,
                    blender=blender,
                    force=force,
                    preview=preview
                )

                results["generated"].append(
                    character_id
                )

                print("STATUS: GENERATED")

        except Exception as error:

            results["failed"].append(
                (character_id, str(error))
            )

            print("STATUS: FAILED")
            print("ERROR:", error)

        finally:

            elapsed = (
                time.perf_counter()
                - character_start
            )

            print(
                "CHARACTER TIME:",
                round(elapsed, 2),
                "seconds"
            )

    if not dry_run:
        build_registry()

    total_time = (
        time.perf_counter() - start_time
    )

    print("\n" + "=" * 60)
    print("TOONFORGE BATCH SUMMARY")
    print("=" * 60)

    print("TOTAL REQUESTED:", len(character_ids))
    print("GENERATED:", len(results["generated"]))
    print("REUSED:", len(results["reused"]))
    print("FAILED:", len(results["failed"]))
    print("PLANNED:", len(results["planned"]))
    print("TOTAL TIME:", round(total_time, 2), "seconds")

    if results["failed"]:

        print("\nFAILED CHARACTERS:")

        for character_id, error in results["failed"]:
            print(character_id, ":", error)

        print("BATCH COMPLETED WITH ERRORS")

    elif dry_run:

        print("TOONFORGE BATCH DRY RUN SUCCESS")

    else:

        print("TOONFORGE BATCH SUCCESS")

    print("=" * 60)

    return results


# ===================================
# COMMAND LINE INTERFACE
# ===================================

def main():

    parser = argparse.ArgumentParser(
        description="ToonForge Batch Character Engine"
    )

    selection = parser.add_mutually_exclusive_group(
        required=True
    )

    selection.add_argument(
        "--all",
        action="store_true"
    )

    selection.add_argument(
        "--characters",
        nargs="+"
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

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    args = parser.parse_args()

    library = load_library()

    character_ids = (
        list(library.keys())
        if args.all
        else args.characters
    )

    results = generate_batch(
        character_ids=character_ids,
        blender=args.blender,
        force=args.force,
        preview=args.preview,
        dry_run=args.dry_run
    )

    raise SystemExit(
        1 if results["failed"] else 0
    )


if __name__ == "__main__":

    main()

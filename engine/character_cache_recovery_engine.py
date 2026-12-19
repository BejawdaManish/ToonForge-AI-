import shutil
import time

from pathlib import Path

from character_library_engine import load_library
from character_asset_engine import generate_character
from character_cache_engine import check_cache, CACHE_FILE
from character_registry_engine import REGISTRY_FILE


ROOT = Path(__file__).resolve().parents[1]

BACKUPS = (
    ROOT / "outputs" / "backups" / "character_recovery"
)

REUSABLE = {"VALID", "UNTRACKED"}

RECOVERABLE = {"STALE", "MISSING", "INVALID"}


def ensure_character_ready(character_id, blender=None):

    library = load_library()

    if character_id not in library:
        raise RuntimeError(
            f"Unknown character: {character_id}"
        )

    entry = library[character_id]

    asset = Path(entry["asset"])

    initial_status = check_cache(entry)

    print("\nCHARACTER CACHE:", character_id)
    print("INITIAL STATUS:", initial_status)

    if initial_status in REUSABLE:

        print("RECOVERY ACTION: REUSE")

        return {
            "character_id": character_id,
            "initial_status": initial_status,
            "final_status": initial_status,
            "action": "REUSED",
            "backup": None
        }

    if initial_status not in RECOVERABLE:

        raise RuntimeError(
            f"Unsupported cache status: {initial_status}"
        )

    blender = blender or shutil.which("blender")

    if not blender:
        raise RuntimeError("Blender executable not found")

    backup_dir = (
        BACKUPS / character_id / str(time.time_ns())
    )

    backup_dir.mkdir(parents=True, exist_ok=False)

    protected = {
        "asset": asset,
        "asset_blend1": Path(str(asset) + "1"),
        "preview": Path(entry["preview"]),
        "cache": CACHE_FILE,
        "registry": REGISTRY_FILE
    }

    snapshots = {}

    # Back up files before changing anything.

    for name, path in protected.items():

        if path.exists() and not path.is_file():

            raise RuntimeError(
                f"Unexpected file type: {path}"
            )

        if path.is_file():

            destination = (
                backup_dir / f"{name}_{path.name}"
            )

            shutil.copy2(path, destination)

            snapshots[name] = destination

        else:

            snapshots[name] = None

    print("BACKUP:", backup_dir)
    print("RECOVERY ACTION: REGENERATE")

    try:

        # Ensure an old asset cannot be mistaken
        # for a newly generated asset.

        asset.unlink(missing_ok=True)

        generate_character(
            character_id=character_id,
            blender=blender,
            force=True,
            preview=False
        )

        refreshed = load_library()[character_id]

        final_status = check_cache(refreshed)

        if final_status != "VALID":

            raise RuntimeError(
                f"Recovery validation failed: "
                f"{final_status}"
            )

        if not asset.is_file():

            raise FileNotFoundError(asset)

        if asset.stat().st_size <= 0:

            raise RuntimeError("Recovered asset is empty")

    except BaseException as error:

        print("RECOVERY FAILED:", error)
        print("STARTING ROLLBACK")

        rollback_errors = []

        for name, path in protected.items():

            try:

                snapshot = snapshots[name]

                if snapshot is None:

                    path.unlink(missing_ok=True)

                else:

                    path.parent.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    shutil.copy2(snapshot, path)

            except Exception as rollback_error:

                rollback_errors.append(
                    f"{name}: {rollback_error}"
                )

        if rollback_errors:

            raise RuntimeError(
                f"Rollback incomplete. "
                f"Backup: {backup_dir}. "
                f"Errors: {rollback_errors}"
            ) from error

        print("ROLLBACK: PASSED")

        raise

    print("FINAL STATUS:", final_status)
    print("TOONFORGE CHARACTER RECOVERY SUCCESS")

    return {
        "character_id": character_id,
        "initial_status": initial_status,
        "final_status": final_status,
        "action": "RECOVERED",
        "backup": str(backup_dir)
    }
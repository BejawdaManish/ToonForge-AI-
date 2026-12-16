
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

CACHE_FILE = (
    ROOT / "config" / "registry"
    / "character_cache.json"
)

ENGINE_DIR = ROOT / "engine"

DEPENDENCIES = [
    "character_template_engine.py",
    "character_engine.py",
    "hair_engine.py",
    "clothing_engine.py",
    "accessory_engine.py",
    "facial_hair_engine.py",
    "character_validator.py",
    "advanced_character_engine.py",
]


# ===================================
# CONFIGURATION FINGERPRINT
# ===================================

def calculate_fingerprint(config_path):

    config = json.loads(
        Path(config_path).read_text(
            encoding="utf-8-sig"
        )
    )

    normalized = json.dumps(
        config,
        sort_keys=True,
        separators=(",", ":")
    )

    fingerprint = hashlib.sha256()

    fingerprint.update(
        normalized.encode("utf-8")
    )

    for filename in DEPENDENCIES:

        path = ENGINE_DIR / filename

        fingerprint.update(
            filename.encode("utf-8")
        )

        if path.is_file():

            fingerprint.update(
                path.read_bytes()
            )

        else:

            fingerprint.update(b"MISSING")

    return fingerprint.hexdigest()


# ===================================
# LOAD CACHE
# ===================================

def load_cache():

    if not CACHE_FILE.is_file():
        return {}

    try:

        cache = json.loads(
            CACHE_FILE.read_text(
                encoding="utf-8"
            )
        )

        return cache if isinstance(cache, dict) else {}

    except (OSError, ValueError):

        return {}


# ===================================
# SAVE CACHE
# ===================================

def save_cache(cache):

    CACHE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = CACHE_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(cache, indent=4),
        encoding="utf-8"
    )

    temporary.replace(CACHE_FILE)


# ===================================
# CHECK ASSET CACHE
# ===================================

def check_cache(character):

    asset = Path(character["asset"])

    if not asset.is_file():

        return "MISSING"

    if asset.stat().st_size == 0:

        return "INVALID"

    cache = load_cache()

    entry = cache.get(character["id"])

    if not isinstance(entry, dict):

        return "UNTRACKED"

    fingerprint = calculate_fingerprint(
        character["config"]
    )

    if entry.get("fingerprint") != fingerprint:

        return "STALE"

    if entry.get("asset_size") != asset.stat().st_size:

        return "STALE"

    if entry.get("asset_mtime") != asset.stat().st_mtime_ns:

        return "STALE"

    return "VALID"


# ===================================
# REGISTER GENERATED ASSET
# ===================================

def update_cache(character):

    asset = Path(character["asset"])

    if not asset.is_file() or asset.stat().st_size == 0:

        raise ValueError("Cannot cache missing asset")

    cache = load_cache()

    cache[character["id"]] = {

        "fingerprint": calculate_fingerprint(
            character["config"]
        ),

        "asset": asset.relative_to(
            ROOT
        ).as_posix(),

        "asset_size": asset.stat().st_size,

        "asset_mtime": asset.stat().st_mtime_ns,

        "updated_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    save_cache(cache)

    print("CACHE UPDATED:", character["id"])


# ===================================
# DISPLAY CACHE STATUS
# ===================================

def display_cache():

    from character_library_engine import load_library

    library = load_library()

    print("=" * 60)
    print("TOONFORGE CHARACTER CACHE")
    print("=" * 60)

    counts = {}

    for character in library.values():

        status = check_cache(character)

        counts[status] = counts.get(status, 0) + 1

        print(
            f"{character['id']:25} {status}"
        )

    print("=" * 60)

    for status, count in sorted(counts.items()):

        print(f"{status}: {count}")

    print("=" * 60)


if __name__ == "__main__":

    display_cache()

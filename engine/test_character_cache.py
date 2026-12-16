
import json
import tempfile
from pathlib import Path

from character_library_engine import load_library
from character_cache_engine import (
    check_cache,
    calculate_fingerprint
)

library = load_library()

character = library["gamer_01"]

original_config = Path(character["config"])

print("=" * 60)
print("TOONFORGE CACHE INVALIDATION TEST")
print("=" * 60)

# Test 1: Existing cache

status = check_cache(character)

print("ORIGINAL CACHE:", status)

assert status == "VALID"

# Test 2: Configuration change

config = json.loads(
    original_config.read_text(
        encoding="utf-8-sig"
    )
)

original_hash = calculate_fingerprint(
    original_config
)

with tempfile.TemporaryDirectory() as directory:

    temporary_config = (
        Path(directory) / "gamer_test.json"
    )

    config["hair"]["color"] = "#FF0000"

    temporary_config.write_text(
        json.dumps(config, indent=4),
        encoding="utf-8"
    )

    modified_hash = calculate_fingerprint(
        temporary_config
    )

    print(
        "FINGERPRINT CHANGED:",
        original_hash != modified_hash
    )

    assert original_hash != modified_hash

    modified_character = dict(character)

    modified_character["config"] = str(
        temporary_config
    )

    modified_status = check_cache(
        modified_character
    )

    print("MODIFIED CACHE:", modified_status)

    assert modified_status == "STALE"

# Test 3: Original asset remains valid

final_status = check_cache(character)

print("FINAL ORIGINAL CACHE:", final_status)

assert final_status == "VALID"

print("=" * 60)
print("ALL CACHE TESTS PASSED")
print("=" * 60)

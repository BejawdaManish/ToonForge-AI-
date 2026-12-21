import sys
import json
import tempfile

from pathlib import Path
from copy import deepcopy

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from services.story_editor import build_story

from services.production_request import (
    build_production_request,
    build_production_command
)

story, speakers = build_story(
    "The Late Student",
    "classroom",
    "Teacher: Why are you late today?\n"
    "Student: Sir, I missed the bus!\n"
    "Teacher: What happened this morning?\n"
    "Student: My alarm stopped working!\n"
    "Teacher: Please arrive early tomorrow.\n"
    "Student: Yes sir, I promise!"
)

casting = {
    "language": "en",
    "voice_backend": "piper",
    "characters": [
        {
            "speaker": "A",
            "character_id": "teacher_01",
            "voice_model": "en_US-ryan-medium"
        },
        {
            "speaker": "B",
            "character_id": "student_01",
            "voice_model": "en_US-lessac-medium"
        }
    ]
}

request = build_production_request(
    episode="studio_test",
    story=story,
    casting=casting
)

assert request["episode"] == "studio_test"
assert request["language"] == "en"
assert request["voice_backend"] == "piper"
assert request["resolution"] == [720, 1280]
assert request["fps"] == 30
assert request["story"]["environment"] == "classroom"

assert request["story"]["cast"] == {
    "A": "teacher_01",
    "B": "student_01"
}

assert request["story"]["voices"] == {
    "A": "en_US-ryan-medium",
    "B": "en_US-lessac-medium"
}

assert "cast" not in story
assert "voices" not in story

print("PRODUCTION CONFIGURATION: PASSED")
print("CHARACTER PRESERVATION: PASSED")
print("VOICE PRESERVATION: PASSED")
print("ORIGINAL STORY PROTECTION: PASSED")

with tempfile.TemporaryDirectory() as directory:

    command = build_production_command(
        request,
        destination_root=directory
    )

    story_path = Path(
        command[command.index("--story-file") + 1]
    )

    assert story_path.is_file()

    restored = json.loads(
        story_path.read_text(encoding="utf-8")
    )

    assert restored == request["story"]

    assert "--vertical" in command

    assert command[
        command.index("--episode") + 1
    ] == "studio_test"

    print("STORY EXPORT: PASSED")
    print("CLI COMMAND GENERATION: PASSED")

    print("\nGENERATED COMMAND:")
    print(command)

cases = []

invalid = deepcopy(casting)
invalid["language"] = "hi"
cases.append(invalid)

invalid = deepcopy(casting)
invalid["voice_backend"] = "indic-parler"
cases.append(invalid)

invalid = deepcopy(casting)
invalid["characters"][1]["character_id"] = "teacher_01"
cases.append(invalid)

invalid = deepcopy(casting)
invalid["characters"][1]["voice_model"] = "en_US-ryan-medium"
cases.append(invalid)

invalid = deepcopy(casting)
invalid["characters"] = invalid["characters"][:1]
cases.append(invalid)

for invalid in cases:

    try:
        build_production_request(
            "studio_test",
            story,
            invalid
        )

    except ValueError as error:
        print("INVALID REQUEST REJECTED:", error)

    else:
        raise AssertionError("Invalid request accepted")

print("=" * 60)
print("INVALID REQUEST TESTS: 5/5")
print("FAILED: 0")
print("TOONFORGE PRODUCTION REQUEST SUCCESS")

import sys
import json
import tempfile
from pathlib import Path
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.production_submission import (
    validate_submission,
    save_submission
)

from services.story_editor import build_story

story, speakers = build_story(
    "Studio Production Test",
    "gaming_room",
    "Gamer: Are you ready?\n"
    "Student: Yes, let us play!\n"
    "Gamer: Can you beat me?\n"
    "Student: Watch and learn!\n"
    "Gamer: Are you sure?\n"
    "Student: Let us find out!"
)

assert validate_submission("studio_test", story, "en")

with tempfile.TemporaryDirectory() as directory:

    destination = save_submission(
        "studio_test",
        story,
        destination_root=directory,
        language="en"
    )

    restored = json.loads(
        destination.read_text(encoding="utf-8")
    )

    assert restored == story

print("VALID STORY SUBMISSION: PASSED")

cases = []

def add_case(name, modify):

    invalid = deepcopy(story)
    modify(invalid)
    cases.append((name, invalid))

add_case(
    "Too few dialogues",
    lambda s: s.update(dialogue=s["dialogue"][:2])
)

add_case(
    "Too many dialogues",
    lambda s: s.update(dialogue=s["dialogue"] * 3)
)

add_case(
    "Dialogue exceeds 12 words",
    lambda s: s["dialogue"][0].update(text="word " * 13)
)

add_case(
    "Repeated speaker",
    lambda s: s["dialogue"][1].update(speaker="A")
)

add_case(
    "Invalid environment",
    lambda s: s.update(environment="invalid")
)

add_case(
    "Invalid emotion",
    lambda s: s["dialogue"][0].update(emotion="invalid")
)

add_case(
    "Empty title",
    lambda s: s.update(title="")
)

add_case(
    "Empty dialogue",
    lambda s: s["dialogue"][0].update(text="")
)

add_case(
    "Total word limit exceeded",
    lambda s: s.update(dialogue=[
        {**line, "text": "word " * 11}
        for line in s["dialogue"]
    ])
)

passed = 0

for name, invalid in cases:

    try:
        validate_submission("studio_test", invalid, "en")

    except ValueError as error:

        print(name, "| PASSED |", error)
        passed += 1

    else:
        raise AssertionError(f"Invalid story accepted: {name}")

try:
    validate_submission("studio_test", story, "hi")
except ValueError:
    print("HINDI SCRIPT VALIDATION: PASSED")
    passed += 1
else:
    raise AssertionError("English accepted as Hindi")

assert passed == 10

print("=" * 60)
print("INVALID TESTS:", passed)
print("FAILED: 0")
print("TOONFORGE UNIFIED VALIDATION SUCCESS")

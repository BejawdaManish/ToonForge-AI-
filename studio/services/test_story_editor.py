import json
from tempfile import TemporaryDirectory
from pathlib import Path

from story_editor import build_story, save_story

RAW_STORY = """
Teacher: Why are you late today?
Student: Sir, I was following a traffic sign.
Teacher: What traffic sign?
Student: School ahead, go slow!
Teacher: Do you think this is funny?
Student: No sir, I think it is the law!
"""

story, speakers = build_story(
    "The Late Student",
    "classroom",
    RAW_STORY
)

assert len(story["dialogue"]) == 6
assert len(speakers) == 2

assert speakers[0]["id"] == "A"
assert speakers[1]["id"] == "B"

assert story["dialogue"][0]["speaker"] == "A"
assert story["dialogue"][1]["speaker"] == "B"

assert story["environment"] == "classroom"

with TemporaryDirectory() as folder:

    path = save_story(
        story,
        Path(folder) / "story.json"
    )

    loaded = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert loaded == story

invalid_stories = [
    "",
    "Invalid dialogue",
    "Teacher:",
    ": Hello",
    "Teacher: " + "word " * 31
]

for invalid in invalid_stories:

    try:
        build_story(
            "Invalid Test",
            "classroom",
            invalid
        )
    except ValueError:
        continue

    raise AssertionError(
        f"Invalid story accepted: {invalid}"
    )

print("=" * 60)
print("TOONFORGE STUDIO STORY EDITOR TEST")
print("=" * 60)
print("TITLE:", story["title"])
print("ENVIRONMENT:", story["environment"])
print("SPEAKERS:", len(speakers))
print("DIALOGUES:", len(story["dialogue"]))
print("INVALID INPUT TESTS:", len(invalid_stories))
print("JSON EXPORT: PASSED")
print("SPEAKER DETECTION: PASSED")
print("VALIDATION: PASSED")
print("=" * 60)
print(json.dumps(story, indent=4))
print("=" * 60)
print("TOONFORGE STUDIO STORY EDITOR SUCCESS")

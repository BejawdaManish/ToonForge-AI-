import json

from environment_registry import load_environments
from story_editor import build_story

raw_story = """
Teacher: Why are you late today?
Student: Sir, I missed the bus!
"""

environments = load_environments()

passed = 0

print("=" * 65)
print("TOONFORGE ENVIRONMENT STORY INTEGRATION TEST")
print("=" * 65)

for environment in environments:

    environment_id = environment["id"]

    story, speakers = build_story(
        "Environment Integration Test",
        environment_id,
        raw_story
    )

    restored = json.loads(
        json.dumps(story, ensure_ascii=False)
    )

    assert restored["environment"] == environment_id
    assert len(restored["dialogue"]) == 2
    assert len(speakers) == 2
    assert environment["preview_available"]

    passed += 1

    print(
        environment_id,
        "| STORY JSON: PASSED",
        "| PREVIEW: PASSED"
    )

assert passed == 8

print("=" * 65)
print("TOTAL TESTS:", len(environments))
print("PASSED:", passed)
print("FAILED:", len(environments) - passed)
print("TOONFORGE ENVIRONMENT STORY INTEGRATION SUCCESS")

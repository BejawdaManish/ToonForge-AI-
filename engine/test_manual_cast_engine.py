from manual_cast_engine import resolve_manual_cast
from character_library_engine import load_library

library = load_library()

print("=" * 60)
print("TOONFORGE MANUAL CAST ENGINE TEST")
print("=" * 60)

story = {
    "cast": {
        "A": "teacher_01",
        "B": "student_01"
    }
}

selected = resolve_manual_cast(story, library)

assert selected[0]["id"] == "teacher_01"
assert selected[1]["id"] == "student_01"

print("MANUAL CHARACTER ASSIGNMENT: PASSED")

assert resolve_manual_cast({}, library) is None

print("AUTOMATIC CAST COMPATIBILITY: PASSED")

passed = 0

for first in library:

    for second in library:

        if first == second:
            continue

        selected = resolve_manual_cast(
            {"cast": {"A": first, "B": second}},
            library
        )

        assert selected[0]["id"] == first
        assert selected[1]["id"] == second

        passed += 1

assert passed == len(library) * (len(library) - 1)

invalid_cases = [
    {"A": "teacher_01"},
    {"A": "teacher_01", "B": "teacher_01"},
    {"A": "invalid", "B": "student_01"},
    {"A": "teacher_01", "B": 123},
    ["teacher_01", "student_01"],
    {"A": "teacher_01", "B": "student_01", "C": "gamer_01"}
]

for assignments in invalid_cases:

    try:
        resolve_manual_cast(
            {"cast": assignments},
            library
        )

    except ValueError as error:
        print("INVALID CAST REJECTED:", error)

    else:
        raise AssertionError("Invalid cast accepted")

print("=" * 60)
print("REGISTERED CHARACTERS:", len(library))
print("VALID CHARACTER COMBINATIONS:", passed)
print("INVALID CAST TESTS:", len(invalid_cases))
print("FAILED: 0")
print("TOONFORGE MANUAL CAST ENGINE SUCCESS")

from character_registry import (
    load_characters,
    available_characters,
    suggest_character
)

characters = load_characters()
available = available_characters()

print("=" * 65)
print("TOONFORGE STUDIO CHARACTER REGISTRY")
print("=" * 65)

for character in characters:

    print(
        character["id"],
        "| PERSONALITY:", character["personality"],
        "| ASSET:", character["available"],
        "| PREVIEW:", character["preview_available"]
    )

print("=" * 65)
print("REGISTERED CHARACTERS:", len(characters))
print("AVAILABLE CHARACTERS:", len(available))

teacher = suggest_character("Teacher", available)
student = suggest_character("Student", available)

print("TEACHER SUGGESTION:", teacher)
print("STUDENT SUGGESTION:", student)

assert len(characters) == 11
assert len({c["id"] for c in characters}) == 11
assert len(available) == 11
assert teacher == "teacher_01"
assert student == "student_01"

print("=" * 65)
print("TOONFORGE CHARACTER REGISTRY SUCCESS")

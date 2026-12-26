import sys
from pathlib import Path

CHARACTERS = (
    "athlete_01",
    "businessman_01",
    "college_student_01",
    "developer_01",
    "doctor_01",
    "gamer_01",
    "scientist_01",
    "student_01",
    "tall_student_01",
    "teacher_01",
    "traveller_01"
)

test_path = Path(
    "engine/test_emotional_contact_walking.py"
)

original = test_path.read_text(encoding="utf-8")

assert original.count('"college_student_01"') == 1

reports = []

for character in CHARACTERS:

    print("=" * 60)
    print("TESTING CHARACTER:", character)
    print("=" * 60)

    source = original.replace(
        '"college_student_01"',
        repr(character),
        1
    )

    namespace = {
        "__name__": "__main__",
        "__file__": str(test_path)
    }

    exec(
        compile(source, str(test_path), "exec"),
        namespace
    )

    reports.append({
        "character": character,
        "scenarios": len(namespace["SCENARIOS"]),
        "frames": namespace["total_frames"],
        "support_checks": namespace["total_support_checks"],
        "placement_checks": namespace["total_placement_checks"],
        "target_error": namespace["maximum_target_error"],
        "penetration": namespace["maximum_penetration"],
        "support_drift": namespace["maximum_support_drift"],
        "endpoint_error": namespace["maximum_endpoint_error"]
    })

    print("CHARACTER:", character)
    print("RESULT: PASSED")


print("=" * 60)
print("UNIVERSAL EMOTIONAL CONTACT WALKING SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(CHARACTERS))
print("PASSED CHARACTERS:", len(reports))

for key in (
    "scenarios",
    "frames",
    "support_checks",
    "placement_checks"
):

    print(
        key.upper() + ":",
        sum(report[key] for report in reports)
    )

for key in (
    "target_error",
    "penetration",
    "support_drift",
    "endpoint_error"
):

    value = max(
        report[key]
        for report in reports
    )

    assert value <= 0.0001

    print("MAXIMUM", key.upper() + ":", value)

assert len(reports) == len(CHARACTERS)

print("FAILED: 0")
print("TOONFORGE UNIVERSAL EMOTIONAL CONTACT WALKING SUCCESS")

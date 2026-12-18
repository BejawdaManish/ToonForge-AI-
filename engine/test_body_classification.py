import json
from pathlib import Path

from body_language_engine import BodyLanguageEngine

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"

source = OUTPUT / "geometry_architecture_report.json"

data = json.loads(
    source.read_text(encoding="utf-8-sig")
)

totals = {
    region: 0
    for region in BodyLanguageEngine.REGIONS
}

totals["unknown"] = 0

results = []
passed = 0
failed = 0

for character in data["results"]:

    names = [
        obj["name"]
        for obj in character["objects"]
    ]

    groups = BodyLanguageEngine.classify_geometry(
        names
    )

    print("\n" + "=" * 60)
    print("CHARACTER:", character["character"])
    print("=" * 60)

    for region, objects in groups.items():

        totals[region] += len(objects)

        print(region.upper(), ":", len(objects))

    errors = []

    if groups["unknown"]:
        errors.append("Unclassified geometry")

        for name in groups["unknown"]:
            print("UNKNOWN OBJECT:", name)

    if len(groups["arms"]) != 6:
        errors.append("Invalid arm geometry count")

    if "Body" not in groups["torso"]:
        errors.append("Missing torso geometry")

    if "Head" not in groups["head"]:
        errors.append("Missing head geometry")

    if not groups["lower_body"]:
        errors.append("Missing lower body geometry")

    if sum(map(len, groups.values())) != len(names):
        errors.append("Geometry count mismatch")

    if errors:
        failed += 1
        print("STATUS: FAILED")
        print("ERRORS:", errors)
    else:
        passed += 1
        print("STATUS: PASSED")

    results.append({
        "character": character["character"],
        "groups": groups,
        "errors": errors
    })

summary = {
    "characters": len(results),
    "passed": passed,
    "failed": failed,
    "total_geometry": sum(totals.values()),
    "regions": totals
}

report = {
    "summary": summary,
    "results": results
}

path = OUTPUT / "body_classification_report.json"

path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("BODY LANGUAGE CLASSIFICATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    if key == "regions":
        for region, count in value.items():
            print(region.upper(), ":", count)
    else:
        print(key.upper(), ":", value)

print("REPORT:", path)

if failed:
    raise RuntimeError(
        "Body classification requires refinement"
    )

print("TOONFORGE BODY CLASSIFICATION SUCCESS")

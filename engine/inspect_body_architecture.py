import bpy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TEMPLATES = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/body_language"

OUTPUT.mkdir(parents=True, exist_ok=True)

results = []

for template in sorted(TEMPLATES.glob("*.blend")):

    bpy.ops.wm.open_mainfile(filepath=str(template))

    scene = bpy.context.scene

    bpy.context.view_layer.update()

    print("\n" + "=" * 60)
    print("CHARACTER:", template.stem)
    print("=" * 60)

    objects = []

    for obj in sorted(scene.objects, key=lambda o: o.name):

        if obj.type not in {"MESH", "CURVE"}:
            continue

        if obj.name == "Ground":
            continue

        data = {
            "name": obj.name,
            "type": obj.type,
            "location": [
                round(v, 5)
                for v in obj.matrix_world.translation
            ],
            "dimensions": [
                round(v, 5)
                for v in obj.dimensions
            ],
            "parent": (
                obj.parent.name
                if obj.parent else None
            )
        }

        objects.append(data)

        print(
            obj.name,
            "| Location:", data["location"],
            "| Dimensions:", data["dimensions"]
        )

    results.append({
        "character": template.stem,
        "geometry_count": len(objects),
        "objects": objects
    })

report = {
    "characters": len(results),
    "total_geometry": sum(
        item["geometry_count"]
        for item in results
    ),
    "results": results
}

path = OUTPUT / "geometry_architecture_report.json"

path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("BODY LANGUAGE ARCHITECTURE SUMMARY")
print("=" * 60)

print("CHARACTERS:", report["characters"])
print("TOTAL GEOMETRY:", report["total_geometry"])
print("REPORT:", path)
print("TOONFORGE BODY ARCHITECTURE INSPECTION SUCCESS")

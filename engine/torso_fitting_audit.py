import bpy
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/torso_fitting"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01",
)


def vector(value):
    return [round(float(v), 6) for v in value]


def inspect_object(obj):

    return {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "location": vector(obj.location),
        "world_location": vector(
            obj.matrix_world.translation
        ),
        "rotation": vector(obj.rotation_euler),
        "scale": vector(obj.scale),
        "dimensions": vector(obj.dimensions),
        "matrix_world": [
            vector(row) for row in obj.matrix_world
        ],
        "children": [
            child.name for child in obj.children
        ],
        "materials": [
            slot.material.name
            for slot in obj.material_slots
            if slot.material
        ],
        "modifiers": [
            modifier.type for modifier in obj.modifiers
        ],
        "constraints": [
            constraint.type
            for constraint in obj.constraints
        ],
        "animation_data": obj.animation_data is not None,
        "vertices": (
            len(obj.data.vertices)
            if obj.type == "MESH" else 0
        ),
    }


def main():

    report = {}

    for character in CHARACTERS:

        path = ASSETS / f"{character}.blend"

        if not path.is_file():
            raise RuntimeError(f"Missing template: {path}")

        bpy.ops.wm.open_mainfile(filepath=str(path))
        bpy.context.view_layer.update()

        objects = [
            inspect_object(obj)
            for obj in bpy.context.scene.objects
        ]

        report[character] = objects

        print("=" * 60)
        print("CHARACTER:", character)
        print("TOTAL OBJECTS:", len(objects))

        for obj in objects:

            name = obj["name"].lower()

            if any(word in name for word in (
                "torso", "body", "chest", "waist",
                "shoulder", "neck", "arm", "hip",
                "shirt", "collar", "tie", "root"
            )):

                print(
                    obj["name"],
                    "| PARENT:", obj["parent"],
                    "| DIMENSIONS:", obj["dimensions"],
                    "| WORLD:", obj["world_location"]
                )

    destination = OUTPUT / "torso_fitting_audit.json"

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("=" * 60)
    print("CHARACTERS AUDITED:", len(report))
    print("REPORT:", destination)
    print("TOONFORGE TORSO FITTING AUDIT SUCCESS")


if __name__ == "__main__":
    main()

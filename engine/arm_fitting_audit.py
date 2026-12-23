import bpy
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "outputs/torso_fitting"

SOURCES = {
    "athlete_01": BASE / "aligned/athlete_01.blend",
    "teacher_01": BASE / "corrected/teacher_01.blend",
    "student_01": BASE / "corrected/student_01.blend",
}

OUTPUT = ROOT / "outputs/arm_fitting"
OUTPUT.mkdir(parents=True, exist_ok=True)


def vec(value):
    return [round(float(v), 6) for v in value]


def main():

    report = {}

    for character, source in SOURCES.items():

        if not source.is_file():
            raise RuntimeError(f"Missing asset: {source}")

        bpy.ops.wm.open_mainfile(filepath=str(source))
        bpy.context.view_layer.update()

        objects = []

        print("=" * 60)
        print("CHARACTER:", character)

        for obj in bpy.context.scene.objects:

            if not any(word in obj.name.lower() for word in (
                "arm", "shoulder", "elbow",
                "wrist", "hand", "gesture"
            )):
                continue

            info = {
                "name": obj.name,
                "type": obj.type,
                "parent": obj.parent.name if obj.parent else None,
                "location": vec(obj.location),
                "world_location": vec(obj.matrix_world.translation),
                "dimensions": vec(obj.dimensions),
                "rotation": vec(obj.rotation_euler),
                "scale": vec(obj.scale),
                "matrix_world": [
                    vec(row) for row in obj.matrix_world
                ],
                "children": [
                    child.name for child in obj.children
                ],
                "constraints": [
                    c.type for c in obj.constraints
                ],
                "modifiers": [
                    m.type for m in obj.modifiers
                ],
                "vertex_groups": [
                    g.name for g in obj.vertex_groups
                ],
            }

            if obj.type == "MESH":

                vertices = [v.co for v in obj.data.vertices]

                if vertices:

                    info["local_min"] = [
                        min(v[i] for v in vertices)
                        for i in range(3)
                    ]

                    info["local_max"] = [
                        max(v[i] for v in vertices)
                        for i in range(3)
                    ]

                    info["local_center"] = [
                        sum(v[i] for v in vertices) / len(vertices)
                        for i in range(3)
                    ]

                info["shape_keys"] = (
                    obj.data.shape_keys is not None
                )

                info["vertex_count"] = len(vertices)

            objects.append(info)

            print(
                obj.name,
                "| TYPE:", obj.type,
                "| PARENT:", info["parent"],
                "| WORLD:", info["world_location"]
            )

        report[character] = objects

    destination = OUTPUT / "arm_fitting_audit.json"

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("=" * 60)
    print("CHARACTERS AUDITED:", len(report))
    print("REPORT:", destination)
    print("TOONFORGE ARM FITTING AUDIT SUCCESS")


if __name__ == "__main__":
    main()

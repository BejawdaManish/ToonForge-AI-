import bpy
import json

from pathlib import Path
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "outputs/arm_fitting/upgraded"
OUTPUT = ROOT / "outputs/arm_fitting/validation"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01",
)


def evaluated_geometry(obj):

    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)

    mesh = evaluated.to_mesh()

    try:

        vertices = [
            evaluated.matrix_world @ v.co
            for v in mesh.vertices
        ]

        faces = [
            tuple(p.vertices)
            for p in mesh.polygons
        ]

        return vertices, faces

    finally:
        evaluated.to_mesh_clear()


def surface_distance(first, second):

    vertices_a, faces_a = evaluated_geometry(first)
    vertices_b, faces_b = evaluated_geometry(second)

    tree_a = BVHTree.FromPolygons(
        vertices_a, faces_a
    )

    tree_b = BVHTree.FromPolygons(
        vertices_b, faces_b
    )

    intersections = tree_a.overlap(tree_b)

    if intersections:
        return 0.0, len(intersections)

    distances = []

    for vertex in vertices_a:

        result = tree_b.find_nearest(vertex)

        if result[0] is not None:
            distances.append(result[3])

    for vertex in vertices_b:

        result = tree_a.find_nearest(vertex)

        if result[0] is not None:
            distances.append(result[3])

    if not distances:
        raise RuntimeError("Surface measurement failed")

    return min(distances), 0


def main():

    report = {}

    total_checks = 0
    passed = 0
    warnings = 0

    for character in CHARACTERS:

        source = SOURCE / f"{character}.blend"

        if not source.is_file():
            raise RuntimeError(f"Missing: {source}")

        bpy.ops.wm.open_mainfile(filepath=str(source))
        bpy.context.view_layer.update()

        scene = bpy.context.scene

        body = scene.objects["Body"]

        report[character] = []

        print("=" * 60)
        print("CHARACTER:", character)

        for side in ("Left", "Right"):

            upper = scene.objects[f"{side}_Upper_Arm"]
            forearm = scene.objects[f"{side}_Forearm"]
            hand = scene.objects[f"{side}_Hand"]

            joints = (
                ("Shoulder", body, upper),
                ("Elbow", upper, forearm),
                ("Wrist", forearm, hand),
            )

            for joint, first, second in joints:

                distance, intersections = surface_distance(
                    first, second
                )

                status = (
                    "PASSED"
                    if distance <= 0.01
                    else "REVIEW"
                )

                total_checks += 1

                if status == "PASSED":
                    passed += 1
                else:
                    warnings += 1

                result = {
                    "side": side,
                    "joint": joint,
                    "distance": round(distance, 6),
                    "intersection_pairs": intersections,
                    "status": status,
                }

                report[character].append(result)

                print(
                    side,
                    joint,
                    "| DISTANCE:", round(distance, 6),
                    "| INTERSECTIONS:", intersections,
                    "| STATUS:", status
                )

    destination = OUTPUT / "joint_alignment_report.json"

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("=" * 60)
    print("TOONFORGE JOINT ALIGNMENT SUMMARY")
    print("=" * 60)
    print("CHARACTERS:", len(CHARACTERS))
    print("TOTAL JOINT CHECKS:", total_checks)
    print("PASSED:", passed)
    print("REVIEW REQUIRED:", warnings)
    print("REPORT:", destination)
    print("TOONFORGE JOINT ALIGNMENT AUDIT COMPLETED")


if __name__ == "__main__":
    main()

import bpy
import sys
import hashlib
import numpy as np

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from arm_geometry_engine import build_arm_geometry
from body_profile_engine import resolve_body_profile

BASE = ROOT / "outputs/torso_fitting"
OUTPUT = ROOT / "outputs/arm_fitting/upgraded"

OUTPUT.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "athlete_01": BASE / "aligned/athlete_01.blend",
    "teacher_01": BASE / "corrected/teacher_01.blend",
    "student_01": BASE / "corrected/student_01.blend",
}


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def world_points(obj):

    return np.array([
        tuple(obj.matrix_world @ vertex.co)
        for vertex in obj.data.vertices
    ])


def center(obj):
    return Vector(world_points(obj).mean(axis=0))


def fit_arm(obj, segment_type, distal_target, thickness):

    if obj.type != "MESH":
        raise RuntimeError("Expected mesh")

    if obj.data.shape_keys or obj.vertex_groups:
        raise RuntimeError(
            f"Protected geometry: {obj.name}"
        )

    original_matrix = obj.matrix_world.copy()
    inverse = original_matrix.inverted()

    points = world_points(obj)
    midpoint = points.mean(axis=0)

    centered = points - midpoint

    covariance = np.cov(centered.T)

    values, vectors = np.linalg.eigh(covariance)

    axis = Vector(vectors[:, -1]).normalized()

    direction = distal_target - Vector(midpoint)

    if axis.dot(direction) < 0:
        axis.negate()

    reference = Vector((0, 1, 0))

    if abs(axis.dot(reference)) > 0.95:
        reference = Vector((1, 0, 0))

    radial_x = reference.cross(axis).normalized()
    radial_y = axis.cross(radial_x).normalized()

    basis = np.array([
        tuple(radial_x),
        tuple(radial_y),
        tuple(axis)
    ]).T

    projected = centered @ basis

    minimum = projected.min(axis=0)
    maximum = projected.max(axis=0)

    size = maximum - minimum

    if min(size) <= 0.000001:
        raise RuntimeError("Degenerate arm dimensions")

    length = float(size[2])
    radius = float(size[0]) / 2
    depth_ratio = float(size[1] / size[0])

    # Moderate profile adjustment because the original
    # character already has body-specific proportions.

    adjustment = 1.0 + (thickness - 1.0) * 0.35

    vertices, faces = build_arm_geometry(
        segment_type,
        length=length,
        radius=radius,
        depth_ratio=depth_ratio,
        thickness=adjustment
    )

    fitted = []

    for x, y, z in vertices:

        world = (
            Vector(midpoint)
            + radial_x * (
                x + (minimum[0] + maximum[0]) / 2
            )
            + radial_y * (
                y + (minimum[1] + maximum[1]) / 2
            )
            + axis * (z + minimum[2])
        )

        fitted.append(tuple(inverse @ world))

    materials = list(obj.data.materials)

    mesh = bpy.data.meshes.new(
        obj.name + "_AdvancedMesh"
    )

    mesh.from_pydata(fitted, [], faces)
    mesh.validate()
    mesh.update()

    for material in materials:
        mesh.materials.append(material)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    obj.data = mesh

    modifier = obj.modifiers.new(
        "Advanced_Arm_Smoothing",
        "SUBSURF"
    )

    modifier.levels = 1
    modifier.render_levels = 2

    bpy.context.view_layer.update()

    error = max(
        abs(obj.matrix_world[i][j] - original_matrix[i][j])
        for i in range(4)
        for j in range(4)
    )

    if error > 0.000001:
        raise RuntimeError("Object transform changed")

    print("FITTED:", obj.name)
    print("LENGTH:", round(length, 6))
    print("RADIUS:", round(radius, 6))
    print("VERTICES:", len(mesh.vertices))
    print("FACES:", len(mesh.polygons))
    print("TRANSFORM ERROR:", error)


def main():

    passed = 0
    total_arms = 0

    for character, source in SOURCES.items():

        original_hash = checksum(source)

        bpy.ops.wm.open_mainfile(filepath=str(source))
        bpy.context.view_layer.update()

        scene = bpy.context.scene

        original_names = set(scene.objects.keys())

        profile = resolve_body_profile(character)

        thickness = profile["parameters"]["arm_thickness"]

        print("=" * 60)
        print("CHARACTER:", character)
        print("PROFILE:", profile["name"])
        print("ARM THICKNESS:", thickness)

        for side in ("Left", "Right"):

            upper = scene.objects[f"{side}_Upper_Arm"]
            forearm = scene.objects[f"{side}_Forearm"]
            hand = scene.objects[f"{side}_Hand"]

            elbow_target = center(forearm)
            wrist_target = center(hand)

            fit_arm(
                upper,
                "upper_arm",
                elbow_target,
                thickness
            )

            fit_arm(
                forearm,
                "forearm",
                wrist_target,
                thickness
            )

            total_arms += 2

        if set(scene.objects.keys()) != original_names:
            raise RuntimeError("Object inventory changed")

        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.render.resolution_x = 540
        scene.render.resolution_y = 960
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"

        scene.render.filepath = str(
            OUTPUT / f"{character}.png"
        )

        bpy.ops.render.render(write_still=True)

        bpy.ops.wm.save_as_mainfile(
            filepath=str(OUTPUT / f"{character}.blend")
        )

        if checksum(source) != original_hash:
            raise RuntimeError("Source asset changed")

        print("OBJECT INVENTORY: PRESERVED")
        print("SOURCE ASSET: UNCHANGED")
        print("STATUS: PASSED")

        passed += 1

    print("=" * 60)
    print("TOONFORGE ADAPTIVE ARM FITTING SUMMARY")
    print("=" * 60)
    print("TOTAL CHARACTERS:", len(SOURCES))
    print("PASSED:", passed)
    print("ARM SEGMENTS FITTED:", total_arms)
    print("TOONFORGE ADAPTIVE ARM FITTING SUCCESS")


if __name__ == "__main__":
    main()

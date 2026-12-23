import bpy
import sys
import hashlib

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from body_profile_engine import resolve_body_profile
from torso_geometry_engine import build_torso_geometry

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/torso_fitting/corrected"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01",
)


def checksum(path):

    return hashlib.sha256(path.read_bytes()).hexdigest()


def mesh_bounds(vertices):

    points = [Vector(v) for v in vertices]

    minimum = Vector([
        min(v[i] for v in points)
        for i in range(3)
    ])

    maximum = Vector([
        max(v[i] for v in points)
        for i in range(3)
    ])

    return minimum, maximum


def fit_torso(obj, profile):

    if obj.type != "MESH":
        raise RuntimeError(f"Not a mesh: {obj.name}")

    if obj.data.shape_keys:
        raise RuntimeError("Shape keys must be preserved")

    original_matrix = obj.matrix_world.copy()

    original_min, original_max = mesh_bounds(
        [v.co for v in obj.data.vertices]
    )

    original_size = original_max - original_min

    vertices, faces = build_torso_geometry(profile)

    source_min, source_max = mesh_bounds(vertices)
    source_size = source_max - source_min

    fitted_vertices = []

    for vertex in vertices:

        fitted = tuple(
            original_min[i]
            + (
                (vertex[i] - source_min[i])
                / source_size[i]
            ) * original_size[i]
            for i in range(3)
        )

        fitted_vertices.append(fitted)

    # Reduce excessive lower torso depth.
    corrected_vertices = []

    for vertex in fitted_vertices:

        x, y, z = vertex

        height = (
            (z - original_min.z)
            / original_size.z
        )

        if height < 0.30:

            weight = 1.0 - height / 0.30

            center_y = (
                original_min.y + original_max.y
            ) / 2.0

            y = center_y + (
                y - center_y
            ) * (1.0 - 0.25 * weight)

        corrected_vertices.append((x, y, z))

    fitted_vertices = corrected_vertices

    materials = list(obj.data.materials)

    mesh = bpy.data.meshes.new(
        obj.name + "_AdvancedMesh"
    )

    mesh.from_pydata(fitted_vertices, [], faces)
    mesh.validate()
    mesh.update()

    for material in materials:
        mesh.materials.append(material)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    obj.data = mesh

    modifier = obj.modifiers.new(
        "Advanced_Torso_Smoothing",
        "SUBSURF"
    )

    modifier.levels = 1
    modifier.render_levels = 2

    bpy.context.view_layer.update()

    matrix_error = max(
        abs(obj.matrix_world[i][j] - original_matrix[i][j])
        for i in range(4)
        for j in range(4)
    )

    if matrix_error > 0.000001:
        raise RuntimeError("Object transform changed")

    print("FITTED:", obj.name)
    print("VERTICES:", len(mesh.vertices))
    print("FACES:", len(mesh.polygons))
    print("TRANSFORM ERROR:", matrix_error)


def main():

    passed = 0

    for character in CHARACTERS:

        source = ASSETS / f"{character}.blend"
        original_hash = checksum(source)

        bpy.ops.wm.open_mainfile(filepath=str(source))
        bpy.context.view_layer.update()

        scene = bpy.context.scene

        original_names = set(
            obj.name for obj in scene.objects
        )

        profile = resolve_body_profile(character)

        print("=" * 60)
        print("CHARACTER:", character)
        print("PROFILE:", profile["name"])

        for name in ("Body", "Body_Outline"):

            obj = scene.objects.get(name)

            if obj is None:
                raise RuntimeError(f"Missing object: {name}")

            fit_torso(obj, profile["parameters"])

        current_names = set(
            obj.name for obj in scene.objects
        )

        if current_names != original_names:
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

        destination = OUTPUT / f"{character}.blend"

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        if checksum(source) != original_hash:
            raise RuntimeError("Original template changed")

        print("OBJECT INVENTORY: PRESERVED")
        print("SOURCE TEMPLATE: UNCHANGED")
        print("STATUS: PASSED")

        passed += 1

    print("=" * 60)
    print("TOONFORGE TORSO FITTING SUMMARY")
    print("=" * 60)
    print("TOTAL CHARACTERS:", len(CHARACTERS))
    print("PASSED:", passed)
    print("TOONFORGE ADAPTIVE TORSO FITTING SUCCESS")


if __name__ == "__main__":
    main()

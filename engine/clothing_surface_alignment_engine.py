import bpy
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

SOURCE = (
    ROOT / "outputs/torso_fitting/corrected"
    / "athlete_01.blend"
)

OUTPUT = ROOT / "outputs/torso_fitting/aligned"
OUTPUT.mkdir(parents=True, exist_ok=True)


def align_stripe(obj, body, clearance=0.008):

    if obj.type not in ("MESH", "CURVE"):
        raise RuntimeError(
            f"Unsupported clothing type: {obj.type}"
        )

    depsgraph = bpy.context.evaluated_depsgraph_get()
    surface = body.evaluated_get(depsgraph)

    body_matrix = surface.matrix_world.copy()
    body_inverse = body_matrix.inverted()

    object_matrix = obj.matrix_world.copy()
    object_inverse = object_matrix.inverted()

    if obj.type == "MESH":

        obj.data = obj.data.copy()

        points = [
            (vertex, vertex.co.copy())
            for vertex in obj.data.vertices
        ]

    else:

        obj.data = obj.data.copy()
        points = []

        for spline in obj.data.splines:

            if spline.type == "BEZIER":
                raise RuntimeError(
                    "Bezier stripe requires separate handling"
                )

            for point in spline.points:
                points.append(
                    (point, point.co.to_3d())
                )

    if not points:
        raise RuntimeError("No clothing geometry")

    samples = []

    for point, coordinate in points:

        world = object_matrix @ coordinate

        origin = Vector((world.x, world.y - 5, world.z))

        local_origin = body_inverse @ origin

        direction = (
            body_inverse.to_3x3()
            @ Vector((0, 1, 0))
        ).normalized()

        hit, location, normal, index = surface.ray_cast(
            local_origin, direction
        )

        if not hit:
            raise RuntimeError(
                f"Surface miss: {obj.name}"
            )

        target = body_matrix @ location

        samples.append((point, world, target))

    if obj.type == "MESH":

        # Preserve the stripe's approximate depth.
        offsets = [
            world.y - target.y
            for _, world, target in samples
        ]

        center = (min(offsets) + max(offsets)) / 2

    else:
        center = 0.0

    maximum_shift = 0.0

    for point, world, target in samples:

        new_world = world.copy()

        if obj.type == "MESH":
            depth = world.y - target.y - center
        else:
            depth = 0.0

        new_world.y = target.y + depth - clearance

        local = object_inverse @ new_world

        if obj.type == "MESH":
            point.co = local
        else:
            point.co = (*local, point.co.w)

        maximum_shift = max(
            maximum_shift,
            abs(new_world.y - world.y)
        )

    if obj.type == "MESH":
        obj.data.update()

    print("ALIGNED:", obj.name)
    print("SURFACE SAMPLES:", len(samples))
    print("MAXIMUM SHIFT:", round(maximum_shift, 6))


def main():

    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    body = scene.objects.get("Body")

    if body is None:
        raise RuntimeError("Body mesh missing")

    stripes = [
        obj for obj in scene.objects
        if obj.name.startswith(
            "Body_Clothing_JerseyStripe_"
        )
    ]

    if len(stripes) != 2:
        raise RuntimeError(
            f"Expected 2 stripes, found {len(stripes)}"
        )

    for stripe in stripes:
        align_stripe(stripe, body)

    bpy.context.view_layer.update()

    scene.render.filepath = str(
        OUTPUT / "athlete_01.png"
    )

    bpy.ops.render.render(write_still=True)

    bpy.ops.wm.save_as_mainfile(
        filepath=str(OUTPUT / "athlete_01.blend")
    )

    print("=" * 60)
    print("TOONFORGE CLOTHING ALIGNMENT SUMMARY")
    print("STRIPES ALIGNED:", len(stripes))
    print("TOONFORGE CLOTHING ALIGNMENT SUCCESS")


if __name__ == "__main__":
    main()

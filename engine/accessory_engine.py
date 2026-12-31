
import bpy
import math


def create_material(name, color):

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)

    shader = mat.node_tree.nodes.get(
        "Principled BSDF"
    )

    shader.inputs["Base Color"].default_value = (
        *color, 1
    )

    shader.inputs["Roughness"].default_value = 0.4

    return mat


def create_curve(name, points, radius, mat,
                 closed=False):

    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4

    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)

    for point, co in zip(spline.points, points):
        point.co = (*co, 1)

    spline.use_cyclic_u = closed

    obj = bpy.data.objects.new(name, curve)

    bpy.context.scene.collection.objects.link(obj)

    obj.data.materials.append(mat)

    return obj


def create_glasses(style="round"):

    if style not in {"round", "rectangular"}:
        raise ValueError("Unsupported glasses style")

    mat = create_material(
        "Glasses_Frame",
        (0.018, 0.018, 0.025)
    )

    objects = []

    for side, sign in [
        ("Left", -1),
        ("Right", 1)
    ]:

        x = sign * 0.25
        y = -0.64
        z = 3.32

        points = []

        for i in range(64):

            angle = 2 * math.pi * i / 64

            c = math.cos(angle)
            s = math.sin(angle)

            if style == "rectangular":

                c = math.copysign(
                    abs(c) ** 0.35, c
                )

                s = math.copysign(
                    abs(s) ** 0.35, s
                )

            points.append((
                x + 0.205 * c,
                y,
                z + 0.180 * s
            ))

        frame = create_curve(
            f"Head_Accessory_Glasses_{side}",
            points,
            0.0095,
            mat,
            closed=True
        )

        objects.append(frame)

        arm = create_curve(
            f"Head_Accessory_Glasses_Arm_{side}",
            [
                (sign * 0.455, y, z),
                (sign * 0.64, -0.40, z),
                (sign * 0.69, 0.0, z)
            ],
            0.0095,
            mat
        )

        objects.append(arm)

    bridge = create_curve(
        "Head_Accessory_Glasses_Bridge",
        [
            (-0.045, -0.64, 3.32),
            (0.0, -0.66, 3.36),
            (0.045, -0.64, 3.32)
        ],
        0.0095,
        mat
    )

    objects.append(bridge)

    print("GLASSES CREATED:", style)
    print("GLASSES COMPONENTS:", len(objects))

    return objects

# ===================================
# BACKPACK ENGINE
# ===================================

def create_backpack():

    bag_mat = create_material(
        "Backpack_Main",
        (0.055, 0.12, 0.28)
    )

    pocket_mat = create_material(
        "Backpack_Pocket",
        (0.08, 0.18, 0.38)
    )

    strap_mat = create_material(
        "Backpack_Strap",
        (0.025, 0.025, 0.035)
    )

    zipper_mat = create_material(
        "Backpack_Zipper",
        (0.65, 0.65, 0.70)
    )

    objects = []

    def bag_piece(name, location, scale, mat):

        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=32,
            ring_count=24,
            location=location
        )

        obj = bpy.context.object

        obj.name = "Body_Accessory_Backpack_" + name
        obj.scale = scale

        obj.data.materials.append(mat)

        for polygon in obj.data.polygons:
            polygon.use_smooth = True

        objects.append(obj)

        return obj

    # Main backpack

    bag_piece(
        "Main",
        (0, 0.38, 1.95),
        (0.39, 0.25, 0.49),
        bag_mat
    )

    # External pocket

    bag_piece(
        "Pocket",
        (0, 0.59, 1.78),
        (0.29, 0.12, 0.23),
        pocket_mat
    )

    # Shoulder straps

    for side, sign in [
        ("Left", -1),
        ("Right", 1)
    ]:

        strap = create_curve(
            f"Body_Accessory_Backpack_Strap_{side}",
            [
                (sign * 0.27, 0.35, 2.35),
                (sign * 0.30, 0.05, 2.48),
                (sign * 0.30, -0.23, 2.38),
                (sign * 0.29, -0.34, 2.15),
                (sign * 0.30, -0.30, 1.88),
                (sign * 0.33, 0.05, 1.65),
                (sign * 0.28, 0.38, 1.60)
            ],
            0.055,
            strap_mat
        )

        objects.append(strap)

    # Top carrying handle

    handle = create_curve(
        "Body_Accessory_Backpack_Handle",
        [
            (-0.12, 0.38, 2.39),
            (-0.12, 0.38, 2.53),
            (0.12, 0.38, 2.53),
            (0.12, 0.38, 2.39)
        ],
        0.035,
        strap_mat
    )

    objects.append(handle)

    # Pocket zipper

    zipper = create_curve(
        "Body_Accessory_Backpack_Zipper",
        [
            (-0.21, 0.67, 1.88),
            (0, 0.71, 1.91),
            (0.21, 0.67, 1.88)
        ],
        0.012,
        zipper_mat
    )

    objects.append(zipper)

    bag_piece(
        "Zipper_Pull",
        (0.20, 0.68, 1.84),
        (0.025, 0.018, 0.045),
        zipper_mat
    )

    print("BACKPACK CREATED")
    print("BACKPACK COMPONENTS:", len(objects))

    return objects

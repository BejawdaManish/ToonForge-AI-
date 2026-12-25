
import bpy
import math


def resolve_root_x_curve(root):

    if root.parent is not None:
        raise RuntimeError("Expected independent root")

    if len(root.constraints):
        raise RuntimeError("Root constraints unsupported")

    data = root.animation_data

    if data is None:
        return None

    if len(data.drivers) or len(data.nla_tracks):
        raise RuntimeError("Complex root animation unsupported")

    action = data.action

    if action is None:
        return None

    if action.users != 1:
        raise RuntimeError("Shared root action unsupported")

    curves = []

    for layer in action.layers:

        for strip in layer.strips:

            bag = strip.channelbag(
                data.action_slot
            )

            if bag is None:
                continue

            for curve in bag.fcurves:

                if (
                    curve.data_path == "location"
                    and curve.array_index == 0
                ):
                    curves.append(curve)

    if len(curves) != 1:
        raise RuntimeError("Expected one root X curve")

    curve = curves[0]

    if len(curve.modifiers):
        raise RuntimeError("Curve modifiers unsupported")

    if len(curve.sampled_points):
        raise RuntimeError("Sampled curves unsupported")

    if not len(curve.keyframe_points):
        raise RuntimeError("Missing root keyframes")

    return curve


def translate_animated_root_x(scene, root, offset):

    if isinstance(offset, bool):
        raise ValueError("Invalid translation")

    offset = float(offset)

    if not math.isfinite(offset):
        raise ValueError("Invalid translation")

    if abs(offset) <= 1e-12:

        return {
            "root": root.name,
            "offset": 0.0,
            "translated_keyframes": 0,
            "modified": False
        }

    curve = resolve_root_x_curve(root)

    original_frame = scene.frame_current

    translated = 0

    if curve is None:

        root.location.x += offset

    else:

        for point in curve.keyframe_points:

            value = point.co.y
            left = point.handle_left.y
            right = point.handle_right.y

            point.co.y = value + offset
            point.handle_left.y = left + offset
            point.handle_right.y = right + offset

            translated += 1

        curve.update()

    scene.frame_set(original_frame)

    bpy.context.view_layer.update()

    return {
        "root": root.name,
        "offset": offset,
        "translated_keyframes": translated,
        "modified": True
    }

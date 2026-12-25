
import bpy
import sys

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from animated_root_translation_engine import (
    resolve_root_x_curve,
    translate_animated_root_x
)

blend = (
    ROOT / "outputs" /
    "personality_full_movement" /
    "personality_full_movement.blend"
)

bpy.ops.wm.open_mainfile(
    filepath=str(blend)
)

scene = bpy.context.scene

offsets = {
    "A": -0.15,
    "B": 0.15
}

maximum_error = 0.0
maximum_restoration_error = 0.0

checks = 0
restoration_checks = 0

for aid, offset in offsets.items():

    root = bpy.data.objects[
        f"{aid}__Root_Controller"
    ]

    curve = resolve_root_x_curve(root)

    assert curve is not None

    samples = [
        frame + fraction
        for frame in range(
            scene.frame_start,
            scene.frame_end
        )
        for fraction in (
            0.0, 0.25, 0.5, 0.75
        )
    ]

    samples.append(float(scene.frame_end))

    before = {
        frame: curve.evaluate(frame)
        for frame in samples
    }

    metadata = [
        (
            point.co.x,
            point.handle_left.x,
            point.handle_right.x,
            point.interpolation,
            point.handle_left_type,
            point.handle_right_type
        )
        for point in curve.keyframe_points
    ]

    translate_animated_root_x(
        scene, root, offset
    )

    for frame, value in before.items():

        error = abs(
            curve.evaluate(frame)
            - value
            - offset
        )

        maximum_error = max(
            maximum_error, error
        )

        assert error <= 0.0001

        checks += 1

    after_metadata = [
        (
            point.co.x,
            point.handle_left.x,
            point.handle_right.x,
            point.interpolation,
            point.handle_left_type,
            point.handle_right_type
        )
        for point in curve.keyframe_points
    ]

    assert metadata == after_metadata

    translate_animated_root_x(
        scene, root, -offset
    )

    for frame, value in before.items():

        error = abs(
            curve.evaluate(frame) - value
        )

        maximum_restoration_error = max(
            maximum_restoration_error,
            error
        )

        assert error <= 0.0001

        restoration_checks += 1

    print("ACTOR:", aid)
    print("SAMPLES:", len(samples))
    print("KEYFRAME METADATA: PASSED")
    print("INTERPOLATION: PASSED")
    print("RESTORATION: PASSED")

print("=" * 60)
print("ROOT INTERPOLATION SUMMARY")
print("=" * 60)

print("ACTORS:", len(offsets))
print("INTERPOLATION CHECKS:", checks)
print("RESTORATION CHECKS:", restoration_checks)
print("MAXIMUM INTERPOLATION ERROR:", maximum_error)
print("MAXIMUM RESTORATION ERROR:", maximum_restoration_error)
print("FAILED: 0")

print("TOONFORGE ROOT INTERPOLATION SUCCESS")

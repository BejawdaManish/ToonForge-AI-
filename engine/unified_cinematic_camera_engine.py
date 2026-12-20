import bpy
import math

from intelligent_shot_engine import build_shot_plan
from cinematic_shot_camera_engine import (
    create_shot_cameras,
    apply_shot_plan
)
from cinematic_motion_planner import build_motion_plan
from dynamic_camera_engine import apply_camera_push_in


def integrate_cinematic_cameras(scene, timeline, fps):

    plan = build_shot_plan(
        timeline,
        fps,
        scene.frame_start,
        scene.frame_end
    )

    cameras = create_shot_cameras(scene)

    apply_shot_plan(scene, plan, cameras)

    movements = build_motion_plan(plan, fps)

    base_scales = {
        key: camera.data.ortho_scale
        for key, camera in cameras.items()
    }

    motion_by_shot = {
        motion["shot_index"]: motion
        for motion in movements
    }

    animated_keys = {
        (motion["shot_type"], motion["speaker"])
        for motion in movements
    }

    for key in animated_keys:

        cameras[key].data.animation_data_clear()

    for index, shot in enumerate(plan):

        key = (
            shot["shot_type"],
            shot["speaker"]
        )

        if key not in animated_keys:
            continue

        camera = cameras[key]

        camera.data.ortho_scale = base_scales[key]

        motion = motion_by_shot.get(index)

        if motion:

            apply_camera_push_in(
                camera,
                motion["start_frame"],
                motion["end_frame"],
                motion["strength"]
            )

        else:

            for frame in (
                shot["frame"],
                shot["end_frame"]
            ):

                camera.data.keyframe_insert(
                    data_path="ortho_scale",
                    frame=frame
                )

    checks = 0

    for index, shot in enumerate(plan):

        key = (
            shot["shot_type"],
            shot["speaker"]
        )

        camera = cameras[key]

        motion = motion_by_shot.get(index)

        base = base_scales[key]

        minimum = base * (
            1.0 - motion["strength"]
            if motion else 1.0
        )

        previous = None

        for frame in range(
            shot["frame"],
            shot["end_frame"] + 1
        ):

            scene.frame_set(frame)

            assert scene.camera == camera, (
                f"Camera mismatch: {frame}"
            )

            scale = camera.data.ortho_scale

            assert math.isfinite(scale)

            assert minimum - 0.0001 <= scale
            assert scale <= base + 0.0001

            if previous is not None and motion:

                assert scale <= previous + 0.0001

            previous = scale

            checks += 1

        scene.frame_set(shot["frame"])

        assert abs(
            camera.data.ortho_scale - base
        ) < 0.0001

        scene.frame_set(shot["end_frame"])

        assert abs(
            camera.data.ortho_scale - minimum
        ) < 0.0001

    assert checks == (
        scene.frame_end - scene.frame_start + 1
    )

    scene.frame_set(scene.frame_start)

    print("CINEMATIC CAMERAS:", len(cameras))
    print("CINEMATIC SHOTS:", len(plan))
    print("DYNAMIC SHOTS:", len(movements))
    print("STATIC SHOTS:", len(plan) - len(movements))
    print("FRAME CHECKS:", checks)
    print("FAILED: 0")

    return {
        "cameras": cameras,
        "shot_plan": plan,
        "motion_plan": movements,
        "frame_checks": checks
    }

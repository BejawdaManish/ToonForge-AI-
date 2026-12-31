import bpy
import math

from intelligent_shot_engine import build_shot_plan
from cinematic_shot_camera_engine import (
    create_shot_cameras,
    apply_shot_plan
)
from cinematic_motion_planner import build_motion_plan
from dynamic_camera_engine import apply_camera_push_in


def apply_perspective_cameras(scene, cameras, plan):

    from mathutils import Vector

    aspect = (
        scene.render.resolution_x
        / scene.render.resolution_y
    )

    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()

    heads = {}

    actors = sorted({
        speaker for _, speaker in cameras
        if speaker is not None
    })

    for speaker in actors:

        obj = scene.objects[f"{speaker}__Head"]

        evaluated = obj.evaluated_get(
            bpy.context.evaluated_depsgraph_get()
        )

        points = [
            evaluated.matrix_world @ Vector(corner)
            for corner in evaluated.bound_box
        ]

        minimum = Vector([
            min(p[i] for p in points)
            for i in range(3)
        ])

        maximum = Vector([
            max(p[i] for p in points)
            for i in range(3)
        ])

        heads[speaker] = {
            "center": (minimum + maximum) / 2,
            "size": maximum - minimum
        }

    profiles = {
        "wide": (35.0, 0.0, 0.06),
        "medium": (42.0, 18.0, 0.04),
        "close": (55.0, 28.0, 0.02),
        "reaction": (50.0, 38.0, 0.06),
        "ots": (42.0, 45.0, 0.08),
        "side": (45.0, 60.0, 0.04),
        "rear": (35.0, 155.0, 0.10)
    }

    for key, camera in cameras.items():

        scene.frame_set(scene.frame_start)

        shot_type, speaker = key

        lens, angle, elevation = profiles[shot_type]

        base_scale = camera.data.ortho_scale

        if speaker is None:

            center = sum(
                (head["center"] for head in heads.values()),
                Vector((0, 0, 0))
            ) / len(heads)

            target = center.copy()
            target.z *= 0.67

            left = min(
                head["center"].x - head["size"].x / 2
                for head in heads.values()
            )

            right = max(
                head["center"].x + head["size"].x / 2
                for head in heads.values()
            )

            width = right - left

            height = max(
                center.z * 1.35,
                width * 1.05 / aspect
            )

            direction = Vector((0, -1, elevation))

        else:

            head = heads[speaker]

            target = head["center"].copy()
            size = head["size"]

            sign = 1 if head["center"].x <= sum(h["center"].x for h in heads.values()) / len(heads) else -1

            effective_angle = {
                "medium": 12.0,
                "close": 12.0,
                "reaction": 22.0,
                "side": 45.0
            }.get(shot_type, angle)

            radians = math.radians(effective_angle * sign)

            direction = Vector((
                math.sin(radians),
                -math.cos(radians),
                elevation
            ))

            if shot_type == "medium":

                target.z -= size.z * 0.48

                height = max(
                    size.z * 2.55,
                    size.x * 1.35 / aspect
                )

            elif shot_type == "close":

                target.z -= size.z * 0.10

                height = max(
                    size.z * 1.90,
                    size.x * 1.45 / aspect
                )

            elif shot_type == "reaction":

                target.z -= size.z * 0.18

                height = max(
                    size.z * 1.90,
                    size.x * 1.25 / aspect
                )

            else:

                target.z -= size.z * 0.30

                height = max(
                    size.z * 2.30,
                    size.x * 1.40 / aspect
                )

            if shot_type == "ots":

                listener = min(
                    (actor for actor in heads if actor != speaker),
                    key=lambda actor: (
                        heads[actor]["center"] - heads[speaker]["center"]
                    ).length
                )

                other = heads[listener]["center"]

                direction = other - target

                direction.y -= size.z * 0.65
                direction.z += size.z * 0.10

        direction.normalize()

        sensor = 36.0

        distance = (
            height * lens / sensor
            if aspect <= 1.0
            else height * aspect * lens / sensor
        )

        frames = sorted({
            frame
            for shot in plan
            if (
                shot["shot_type"],
                shot["speaker"]
            ) == key
            for frame in (
                shot["frame"],
                shot["end_frame"]
            )
        })

        samples = []

        for frame in frames:

            scene.frame_set(frame)

            samples.append((
                frame,
                camera.data.ortho_scale
            ))

        camera.data.animation_data_clear()

        camera.data.type = "PERSP"
        camera.data.sensor_fit = "AUTO"
        camera.data.sensor_width = sensor
        camera.data.sensor_height = sensor

        camera.location = target + direction * distance

        camera.rotation_euler = (
            target - camera.location
        ).to_track_quat("-Z", "Y").to_euler()

        if shot_type == "ots":

            listener = min(
                    (actor for actor in heads if actor != speaker),
                    key=lambda actor: (
                        heads[actor]["center"] - heads[speaker]["center"]
                    ).length
                )

            foreground = heads[listener]["center"].copy()

            foreground.z -= (
                heads[listener]["size"].z * 0.45
            )

            camera.location = foreground + Vector((
                0.65 if speaker == "A" else -0.65,
                -2.8,
                0.35
            ))

            camera.rotation_euler = (
                target - camera.location
            ).to_track_quat("-Z", "Y").to_euler()

        camera.data.lens = lens
        camera.data.clip_start = 0.05

        for frame, scale in samples:

            camera.data.lens = (
                lens * base_scale / scale
            )

            camera.data.keyframe_insert(
                data_path="lens",
                frame=frame
            )

        camera["toonforge_shot_type"] = shot_type
        camera["toonforge_base_lens"] = lens
        camera["toonforge_view_angle"] = effective_angle if speaker is not None else angle

        print(
            "CINEMATIC PERSPECTIVE:",
            camera.name,
            "LENS:", lens,
            "ANGLE:", camera["toonforge_view_angle"]
        )

    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()


def integrate_cinematic_cameras(scene, timeline, fps):

    plan = build_shot_plan(
        timeline,
        fps,
        scene.frame_start,
        scene.frame_end,
        actors=sorted(
            obj.name.removesuffix("__Head_Motion_Controller")
            for obj in scene.objects
            if obj.name.endswith("__Head_Motion_Controller")
        )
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

    import os

    if os.getenv("TOONFORGE_PERSPECTIVE_CAMERA", "0") == "1":

        apply_perspective_cameras(
            scene, cameras, plan
        )

        print("PERSPECTIVE MODE: ENABLED")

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

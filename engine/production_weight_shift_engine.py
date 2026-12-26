from emotional_animation_config import EmotionalAnimationConfig

import bpy
import math
import os

from unified_emotion_movement_engine import (
    UnifiedEmotionMovementEngine
)

from mathutils import Vector

from active_speaker_engine import ActiveSpeakerEngine
from full_body_weight_shift_engine import FullBodyWeightShiftEngine

TOLERANCE = 1e-4


def matrix_values(matrix):

    return tuple(v for row in matrix for v in row)


def error_between(a, b):

    return max(abs(x - y) for x, y in zip(a, b))


def animate_production_weight_shift(
    scene,
    actors,
    manifest,
    timeline
):

    if scene.get("production_weight_shift"):
        raise RuntimeError("Weight shifting already applied")

    actors = list(actors)

    emotion_posture = (
        EmotionalAnimationConfig().enabled("posture")
    )

    emotional_engine = (
        UnifiedEmotionMovementEngine(actors, timeline)
        if emotion_posture else None
    )

    speaker = ActiveSpeakerEngine(
        [actor["actor_id"] for actor in actors],
        timeline
    )

    actors = [
        actor for actor in actors
        if actor.get("full_body_assembled")
    ]

    total = int(manifest["total_frames"])
    fps = manifest["fps"]
    dt = 1.0 / fps

    dynamic_enabled = (
        os.getenv("TOONFORGE_DYNAMIC_STANDING", "0") == "1"
    )

    dynamic_engines = {}
    dynamic_breathing = {}

    if dynamic_enabled:

        from unified_dynamic_standing_engine import (
            UnifiedDynamicStandingEngine
        )

    engines = {}
    channels = {}
    protected = {}
    baseline = {}
    expected = {}

    scene.frame_set(1)
    bpy.context.view_layer.update()

    for index, actor in enumerate(actors):

        aid = actor["actor_id"]

        engine = FullBodyWeightShiftEngine(actor)
        engine.phase = index * 1.37

        engines[aid] = engine

        if dynamic_enabled:

            dynamic_engines[aid] = (
                UnifiedDynamicStandingEngine(
                    engine.personality,
                    phase_offset=(index * 0.217) % 1.0
                )
            )

            dynamic_breathing[aid] = []


        pelvis = actor["rig"]["pelvis"]
        torso = actor["rig"]["torso"]

        legs = [
            obj
            for name, obj in actor["leg_rig"].controllers.items()
            if name != "Leg_Pelvis_Controller"
        ]

        channels[aid] = [
            (pelvis, "location"),
            (torso, "rotation_euler"),
            *[(obj, "rotation_euler") for obj in legs]
        ]

        modified = {
            obj for obj, channel in channels[aid]
        }

        protected[aid] = [
            obj
            for obj in actor["collection"].objects
            if obj not in modified
        ]

    maximum_foot_displacement_ratio = 0.05

    report = {
        "actors": len(actors),
        "frames": total,
        "actor_frames": 0,
        "speaker_frames": 0,
        "listener_frames": 0,
        "idle_frames": 0,
        "emotion_posture": emotion_posture,
        "emotional_weight_frames": 0,
        "dynamic_emotional_weight_frames": 0,
        "accepted_frames": 0,
        "rejected_frames": 0,
        "foot_displacement_rejections": 0,
        "stable_frames": 0,
        "double_contact_frames": 0,
        "changed_frames": 0,
        "keyframes": 0,
        "protected_checks": 0,
        "playback_checks": 0,
        "maximum_root_error": 0.0,
        "maximum_protected_error": 0.0,
        "maximum_playback_error": 0.0,
        "maximum_pelvis_offset": 0.0,
        "maximum_weight_error": 0.0,
        "maximum_foot_displacement": 0.0,
        "minimum_margin": None,
        "failed": 0
    }

    print("WEIGHT SHIFT: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in actors:

            aid = actor["actor_id"]

            baseline[frame][aid] = {
                "channels": [
                    tuple(getattr(obj, channel))
                    for obj, channel in channels[aid]
                ],
                "protected": [
                    matrix_values(obj.matrix_basis)
                    for obj in protected[aid]
                ],
                "root": matrix_values(
                    actor["rig"]["root"].matrix_world
                ),
                "feet": [
                    actor["objects"][
                        f"{side}_Advanced_Sole"
                    ].matrix_world.translation.copy()
                    for side in ("Left", "Right")
                ]
            }

    print("WEIGHT SHIFT: ANIMATION GENERATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        expected[frame] = {}

        t = (frame - 1) / fps

        for actor in actors:

            aid = actor["actor_id"]

            engine = engines[aid]
            original = baseline[frame][aid]

            pelvis = actor["rig"]["pelvis"]
            torso = actor["rig"]["torso"]

            for (obj, channel), value in zip(
                channels[aid],
                original["channels"]
            ):
                setattr(obj, channel, value)

            bpy.context.view_layer.update()

            state = speaker.evaluate_actor(aid, t)
            role = state["role"]

            report[f"{role}_frames"] += 1

            engine.pelvis_engine.rest_location = (
                pelvis.location.copy()
            )

            previous_offset = (
                engine.pelvis_engine.current_offset
            )

            # Restore the previous correction relative
            # to the current animated baseline.

            distribution = (
                engine.pelvis_engine.distribution.evaluate()
            )

            direction = (
                Vector(distribution["right_foot_center"])
                - Vector(distribution["left_foot_center"])
            ).normalized()

            world_offset = Vector((
                direction.x * previous_offset,
                direction.y * previous_offset,
                0.0
            ))

            if pelvis.parent is not None:

                transform = (
                    pelvis.parent.matrix_world
                    @ pelvis.matrix_parent_inverse
                ).to_3x3()

                local_offset = (
                    transform.inverted() @ world_offset
                )

            else:

                local_offset = world_offset

            pelvis.location += local_offset

            bpy.context.view_layer.update()

            intensity = 0.5
            posture_profile = None

            if emotional_engine is not None:

                emotional_state = emotional_engine.evaluate(
                    aid,
                    t
                )

                posture_profile = emotional_state[
                    "emotion_posture_profile"
                ]

                multiplier = posture_profile[
                    "weight_shift_multiplier"
                ]

                intensity *= multiplier

                report["emotional_weight_frames"] += 1

                if abs(multiplier - 1.0) > 1e-8:

                    report["dynamic_emotional_weight_frames"] += 1

            dynamic_target = None

            if dynamic_enabled:

                dynamic_target = (
                    dynamic_engines[aid].evaluate(
                        dt=dt,
                        role=role,
                        strength=0.5,
                        emotion_profile=posture_profile
                    )
                )

            result = engine.apply(
                dt=dt,
                role=role,
                intensity=intensity,
                base_rotation=original["channels"][1],
                dynamic_target=dynamic_target
            )

            accepted = (
                result["pelvis"]["accepted"]
                and result["stable"]
                and result["contact_count"] == 2
            )

            if dynamic_enabled and accepted:

                bpy.context.view_layer.update()

                foot_separation = (
                    original["feet"][1]
                    - original["feet"][0]
                ).length

                displacement_limit = max(
                    1e-5,
                    foot_separation
                    * maximum_foot_displacement_ratio
                )

                candidate_displacement = max(
                    (
                        actor["objects"][
                            f"{side}_Advanced_Sole"
                        ].matrix_world.translation
                        - position
                    ).length
                    for side, position in zip(
                        ("Left", "Right"),
                        original["feet"]
                    )
                )

                if candidate_displacement > displacement_limit:

                    accepted = False

                    report[
                        "foot_displacement_rejections"
                    ] += 1

            if dynamic_enabled:

                dynamic_breathing[aid].append(
                    dynamic_target["breathing_intensity"]
                    if accepted else 1.0
                )

            if not accepted:

                # Roll back all modified pose channels.

                for (obj, channel), value in zip(
                    channels[aid],
                    original["channels"]
                ):
                    setattr(obj, channel, value)

                engine.pelvis_engine.current_offset = 0.0
                engine.leg_engine.current_bias = 0.0
                engine.torso_engine.current_bias = 0.0

                report["rejected_frames"] += 1

            else:

                report["accepted_frames"] += 1

            bpy.context.view_layer.update()

            measured = (
                engine.pelvis_engine.distribution.evaluate()
            )

            margin = measured["balance_margin"]

            assert math.isfinite(margin)

            report["stable_frames"] += int(
                measured["stable"]
            )

            report["double_contact_frames"] += int(
                measured["contact_count"] == 2
            )

            if report["minimum_margin"] is None:
                report["minimum_margin"] = margin
            else:
                report["minimum_margin"] = min(
                    report["minimum_margin"],
                    margin
                )

            offset = (
                pelvis.location
                - Vector(original["channels"][0])
            ).length

            report["maximum_pelvis_offset"] = max(
                report["maximum_pelvis_offset"],
                offset
            )

            report["maximum_weight_error"] = max(
                report["maximum_weight_error"],
                abs(
                    result["target"]["right_weight"]
                    - measured["right_weight"]
                )
            )

            for side, position in zip(
                ("Left", "Right"),
                original["feet"]
            ):

                sole = actor["objects"][
                    f"{side}_Advanced_Sole"
                ]

                displacement = (
                    sole.matrix_world.translation
                    - position
                ).length

                report["maximum_foot_displacement"] = max(
                    report["maximum_foot_displacement"],
                    displacement
                )

            values = [
                tuple(getattr(obj, channel))
                for obj, channel in channels[aid]
            ]

            changed = any(
                error_between(actual, base) > 1e-6
                for actual, base in zip(
                    values,
                    original["channels"]
                )
            )

            report["changed_frames"] += int(changed)

            for obj, channel in channels[aid]:

                assert obj.keyframe_insert(
                    data_path=channel,
                    frame=frame
                )

                report["keyframes"] += 1

            expected[frame][aid] = values

            report["actor_frames"] += 1

    print("WEIGHT SHIFT: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            aid = actor["actor_id"]
            original = baseline[frame][aid]

            for (obj, channel), wanted in zip(
                channels[aid],
                expected[frame][aid]
            ):

                error = error_between(
                    tuple(getattr(obj, channel)),
                    wanted
                )

                assert error <= TOLERANCE

                report["maximum_playback_error"] = max(
                    report["maximum_playback_error"],
                    error
                )

                report["playback_checks"] += 1

            for obj, wanted in zip(
                protected[aid],
                original["protected"]
            ):

                error = error_between(
                    matrix_values(obj.matrix_basis),
                    wanted
                )

                assert error <= TOLERANCE, (
                    f"Protected transform changed: "
                    f"{obj.name}, frame {frame}"
                )

                report["maximum_protected_error"] = max(
                    report["maximum_protected_error"],
                    error
                )

                report["protected_checks"] += 1

            root_error = error_between(
                matrix_values(
                    actor["rig"]["root"].matrix_world
                ),
                original["root"]
            )

            assert root_error <= TOLERANCE

            report["maximum_root_error"] = max(
                report["maximum_root_error"],
                root_error
            )

            measured = (
                engines[aid].pelvis_engine
                .distribution.evaluate()
            )

            assert measured["stable"], (
                f"Unstable playback: {aid}, frame {frame}"
            )

            assert measured["contact_count"] == 2, (
                f"Contact loss: {aid}, frame {frame}"
            )

    assert report["actor_frames"] == total * len(actors)

    assert report["stable_frames"] == report["actor_frames"]

    assert (
        report["double_contact_frames"]
        == report["actor_frames"]
    )

    assert report["changed_frames"] > 0

    scene.frame_set(1)

    scene["production_weight_shift"] = bool(actors)

    print("=" * 60)
    print("PRODUCTION WEIGHT SHIFT SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper() + ":", value)

    report["dynamic_standing"] = dynamic_enabled

    if dynamic_enabled:

        report["dynamic_standing_frames"] = sum(
            len(values)
            for values in dynamic_breathing.values()
        )

        report["dynamic_breathing"] = dynamic_breathing

        print(
            "DYNAMIC STANDING FRAMES:",
            report["dynamic_standing_frames"]
        )

    return report

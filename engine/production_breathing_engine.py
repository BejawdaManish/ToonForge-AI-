import bpy
import math
import hashlib

from active_speaker_engine import ActiveSpeakerEngine
from conversational_breathing_engine import ConversationalBreathingEngine
from emotion_breathing_engine import EmotionBreathingEngine
from breathing_deformation_engine import BreathingDeformationEngine


TOLERANCE = 0.0001


def snapshot(matrix):

    return tuple(
        value
        for row in matrix
        for value in row
    )


def error_between(a, b):

    return max(
        abs(x - y)
        for x, y in zip(a, b)
    )


def actor_phase(actor):

    identity = (
        f'{actor["character_id"]}:{actor["actor_id"]}'
    )

    digest = hashlib.sha256(
        identity.encode("utf-8")
    ).digest()

    seed = int.from_bytes(
        digest[:8], "big"
    )

    return seed / (2 ** 64) * 2.0 * math.pi


def animate_production_breathing(
    scene,
    actors,
    manifest,
    timeline,
    dynamic_breathing=None
):

    if scene.get("production_breathing"):
        raise RuntimeError("Breathing already applied")

    actors = list(actors)

    speaker = ActiveSpeakerEngine(
        [actor["actor_id"] for actor in actors],
        timeline
    )

    advanced = [
        actor for actor in actors
        if actor.get("full_body_assembled")
    ]

    total = int(manifest["total_frames"])
    fps = float(manifest["fps"])

    if total <= 0 or fps <= 0:
        raise ValueError("Invalid animation timing")

    dt = 1.0 / fps

    engines = {}
    deformation = {}
    protected = {}
    stationary = {}

    baseline = {}
    expected = {}

    fallback_emotions = set()

    counts = {
        "actors": len(advanced),
        "frames": total,
        "actor_frames": 0,
        "speaker_frames": 0,
        "listener_frames": 0,
        "idle_frames": 0,
        "changed_frames": 0,
        "keyframes": 0,
        "protected_checks": 0,
        "foot_checks": 0,
        "playback_checks": 0
    }

    maximum_chest = 0.0
    maximum_abdomen = 0.0

    maximum_root_error = 0.0
    maximum_pelvis_error = 0.0
    maximum_foot_error = 0.0
    maximum_protected_error = 0.0
    maximum_playback_error = 0.0

    scene.frame_set(1)

    bpy.context.view_layer.update()

    for actor in advanced:

        aid = actor["actor_id"]

        engines[aid] = ConversationalBreathingEngine(
            actor["character_id"],
            phase_offset=actor_phase(actor)
        )

        deformation[aid] = BreathingDeformationEngine(
            actor
        )

        animated = tuple(
            deformation[aid].shoulders.values()
        )

        protected[aid] = [
            obj
            for obj in actor["collection"].objects
            if obj not in animated
        ]

        stationary[aid] = [
            actor["objects"][f"{side}_Advanced_Sole"]
            for side in ("Left", "Right")
        ]

        print(
            "BREATHING ACTOR:", aid,
            "CHARACTER:", actor["character_id"],
            "PHASE:", round(actor_phase(actor), 6)
        )

    print("BREATHING: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in advanced:

            aid = actor["actor_id"]
            rig = actor["rig"]

            baseline[frame][aid] = {

                "shoulders":
                    deformation[aid].capture_shoulders(),

                "root": snapshot(
                    rig["root"].matrix_world
                ),

                "pelvis": snapshot(
                    rig["pelvis"].matrix_world
                ),

                "protected": {
                    obj.name: snapshot(obj.matrix_basis)
                    for obj in protected[aid]
                },

                "feet": {
                    obj.name: snapshot(obj.matrix_world)
                    for obj in stationary[aid]
                }
            }

    print("BREATHING: ANIMATION GENERATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        time = (frame - 1) / fps

        expected[frame] = {}

        for actor in advanced:

            aid = actor["actor_id"]

            state = speaker.evaluate_actor(
                aid, time
            )

            role = state["role"]

            emotion = state["emotion"]

            try:

                emotion = (
                    EmotionBreathingEngine.resolve_emotion(
                        emotion
                    )
                )

            except ValueError:

                fallback_emotions.add(str(emotion))
                emotion = "neutral"

            intensity = 1.0

            if dynamic_breathing is not None:

                values = dynamic_breathing.get(aid)

                if values is not None:

                    if len(values) != total:
                        raise RuntimeError(
                            "Dynamic breathing frame mismatch"
                        )

                    intensity = values[frame - 1]

                    if not math.isfinite(intensity):
                        raise ValueError(
                            "Invalid dynamic breathing intensity"
                        )

                    intensity = max(
                        0.0, min(1.0, intensity)
                    )

            result = engines[aid].evaluate(
                dt=dt,
                role=role,
                emotion=emotion,
                intensity=intensity
            )

            applied = deformation[aid].apply(
                result,
                baseline[frame][aid]["shoulders"]
            )

            counts["keyframes"] += (
                deformation[aid].keyframe(frame)
            )

            chest = applied["chest_weight"]
            abdomen = applied["abdomen_weight"]

            expected[frame][aid] = {

                "chest": chest,

                "abdomen": abdomen,

                "shoulders":
                    deformation[aid].capture_shoulders()
            }

            maximum_chest = max(
                maximum_chest, chest
            )

            maximum_abdomen = max(
                maximum_abdomen, abdomen
            )

            if max(chest, abdomen) > 1e-6:

                counts["changed_frames"] += 1

            counts["actor_frames"] += 1
            counts[f"{role}_frames"] += 1

    print("BREATHING: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for actor in advanced:

            aid = actor["actor_id"]
            rig = actor["rig"]

            original = baseline[frame][aid]
            target = expected[frame][aid]

            for keys in deformation[aid].keys.values():

                for channel in ("chest", "abdomen"):

                    error = abs(
                        keys[channel].value
                        - target[channel]
                    )

                    assert error <= TOLERANCE

                    maximum_playback_error = max(
                        maximum_playback_error,
                        error
                    )

                    counts["playback_checks"] += 1

            for side, obj in (
                deformation[aid].shoulders.items()
            ):

                error = error_between(
                    tuple(obj.rotation_euler),
                    target["shoulders"][side]
                )

                assert error <= TOLERANCE

                maximum_playback_error = max(
                    maximum_playback_error,
                    error
                )

                counts["playback_checks"] += 1

            root_error = error_between(
                snapshot(rig["root"].matrix_world),
                original["root"]
            )

            pelvis_error = error_between(
                snapshot(rig["pelvis"].matrix_world),
                original["pelvis"]
            )

            assert root_error <= TOLERANCE
            assert pelvis_error <= TOLERANCE

            maximum_root_error = max(
                maximum_root_error, root_error
            )

            maximum_pelvis_error = max(
                maximum_pelvis_error, pelvis_error
            )

            for obj in protected[aid]:

                error = error_between(
                    snapshot(obj.matrix_basis),
                    original["protected"][obj.name]
                )

                assert error <= TOLERANCE, (
                    f"Protected animation changed: "
                    f"{obj.name}, frame {frame}"
                )

                maximum_protected_error = max(
                    maximum_protected_error,
                    error
                )

                counts["protected_checks"] += 1

            for obj in stationary[aid]:

                error = error_between(
                    snapshot(obj.matrix_world),
                    original["feet"][obj.name]
                )

                assert error <= TOLERANCE

                maximum_foot_error = max(
                    maximum_foot_error,
                    error
                )

                counts["foot_checks"] += 1

    assert counts["actor_frames"] == (
        total * len(advanced)
    )

    assert counts["keyframes"] == (
        counts["actor_frames"] * 6
    )

    assert (
        counts["speaker_frames"]
        + counts["listener_frames"]
        + counts["idle_frames"]
        == counts["actor_frames"]
    )

    if advanced:

        assert counts["changed_frames"] > 0

        assert maximum_chest > 0.0
        assert maximum_abdomen > 0.0

    scene.frame_set(1)

    bpy.context.view_layer.update()

    scene["production_breathing"] = True

    report = {

        **counts,

        "legacy_actors_skipped":
            len(actors) - len(advanced),

        "deformed_meshes":
            len(advanced) * 2,

        "shape_keys":
            len(advanced) * 4,

        "maximum_chest_weight":
            maximum_chest,

        "maximum_abdomen_weight":
            maximum_abdomen,

        "maximum_root_error":
            maximum_root_error,

        "maximum_pelvis_error":
            maximum_pelvis_error,

        "maximum_foot_error":
            maximum_foot_error,

        "maximum_protected_error":
            maximum_protected_error,

        "maximum_playback_error":
            maximum_playback_error,

        "fallback_emotions":
            sorted(fallback_emotions),

        "failed": 0
    }

    print("=" * 60)
    print("PRODUCTION BREATHING SUMMARY")
    print("=" * 60)

    for key, value in report.items():

        print(f"{key.upper()}: {value}")

    print("PRODUCTION BREATHING SUCCESS")

    return report

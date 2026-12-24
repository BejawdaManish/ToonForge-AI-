import bpy
import math

from personality_balance_engine import (
    PersonalityBalanceEngine
)

TOLERANCE = 1e-4


def matrix_values(matrix):
    return tuple(v for row in matrix for v in row)


def error_between(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def animate_production_balance(scene, actors, manifest):

    if scene.get("production_balance"):
        raise RuntimeError("Balance already applied")

    actors = [
        actor for actor in actors
        if actor.get("full_body_assembled")
    ]

    total = int(manifest["total_frames"])
    dt = 1.0 / manifest["fps"]

    scene.frame_set(1)

    engines = {}
    protected = {}
    baseline = {}
    expected = {}

    for actor in actors:

        aid = actor["actor_id"]
        pelvis = actor["rig"]["pelvis"]

        engines[aid] = PersonalityBalanceEngine(actor)

        protected[aid] = [
            obj for obj in actor["collection"].objects
            if obj != pelvis
        ]

    report = {
        "actors": len(actors),
        "frames": total,
        "actor_frames": 0,
        "stable_frames": 0,
        "at_risk_frames": 0,
        "unstable_frames": 0,
        "active_frames": 0,
        "improved_frames": 0,
        "worsened_frames": 0,
        "pelvis_keyframes": 0,
        "protected_checks": 0,
        "playback_checks": 0,
        "maximum_offset": 0.0,
        "maximum_protected_error": 0.0,
        "maximum_playback_error": 0.0,
        "minimum_margin": None,
        "failed": 0
    }

    print("BALANCE: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in actors:

            aid = actor["actor_id"]
            pelvis = actor["rig"]["pelvis"]

            stationary = [
                actor["rig"]["root"],
                *actor["leg_rig"].controllers.values(),
                actor["objects"]["Left_Advanced_Sole"],
                actor["objects"]["Right_Advanced_Sole"]
            ]

            baseline[frame][aid] = {
                "location": tuple(pelvis.location),
                "rotation": tuple(pelvis.rotation_euler),
                "local": [
                    (obj, matrix_values(obj.matrix_basis))
                    for obj in protected[aid]
                ],
                "world": [
                    (obj, matrix_values(obj.matrix_world))
                    for obj in stationary
                ]
            }

    print("BALANCE: COMPENSATION GENERATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        expected[frame] = {}

        for actor in actors:

            aid = actor["actor_id"]
            pelvis = actor["rig"]["pelvis"]
            engine = engines[aid]

            original = baseline[frame][aid]

            pelvis.location = original["location"]

            bpy.context.view_layer.update()

            result = engine.apply(
                original["location"],
                dt=dt
            )

            before = result["balance"]
            correction = result["compensation"]

            mass = engine.balance.mass_engine.evaluate()

            after = engine.balance.support_engine.evaluate(
                mass["ground_projection"]
            )

            margin = after["balance_margin"]
            offset = correction["offset_magnitude"]

            assert math.isfinite(margin)
            assert math.isfinite(offset)

            assert offset <= (
                engine.profile["maximum_offset"]
                + TOLERANCE
            )

            state = before["state"].lower()

            report[state + "_frames"] += 1

            if offset > 1e-6:

                report["active_frames"] += 1

                difference = (
                    margin - before["current_margin"]
                )

                if difference > 1e-6:
                    report["improved_frames"] += 1

                elif difference < -1e-6:
                    report["worsened_frames"] += 1

            report["maximum_offset"] = max(
                report["maximum_offset"], offset
            )

            if report["minimum_margin"] is None:
                report["minimum_margin"] = margin
            else:
                report["minimum_margin"] = min(
                    report["minimum_margin"], margin
                )

            assert pelvis.keyframe_insert(
                data_path="location",
                frame=frame
            )

            expected[frame][aid] = tuple(
                pelvis.location
            )

            report["pelvis_keyframes"] += 1
            report["actor_frames"] += 1

    print("BALANCE: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            aid = actor["actor_id"]
            pelvis = actor["rig"]["pelvis"]

            original = baseline[frame][aid]

            for actual, wanted in (
                (
                    tuple(pelvis.location),
                    expected[frame][aid]
                ),
                (
                    tuple(pelvis.rotation_euler),
                    original["rotation"]
                )
            ):

                error = error_between(actual, wanted)

                assert error <= TOLERANCE

                report["maximum_playback_error"] = max(
                    report["maximum_playback_error"],
                    error
                )

                report["playback_checks"] += 1

            for channel in ("local", "world"):

                for obj, wanted in original[channel]:

                    matrix = (
                        obj.matrix_basis
                        if channel == "local"
                        else obj.matrix_world
                    )

                    error = error_between(
                        matrix_values(matrix),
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

    assert report["actor_frames"] == total * len(actors)

    scene.frame_set(1)

    scene["production_balance"] = bool(actors)

    print("=" * 60)
    print("PRODUCTION BALANCE SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper() + ":", value)

    return report

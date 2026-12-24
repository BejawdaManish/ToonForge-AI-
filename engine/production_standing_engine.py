import bpy
import math

from lower_body_standing_engine import (
    LowerBodyStandingEngine
)

from personality_standing_engine import (
    resolve_standing_profile
)


def animate_production_standing(scene, actors, manifest):

    total = int(manifest["total_frames"])

    engines = {}

    scene.frame_set(1)

    for actor in actors:

        if not actor.get("full_body_assembled"):
            continue

        profile = resolve_standing_profile(
            actor["character_id"]
        )

        engines[actor["actor_id"]] = (
            LowerBodyStandingEngine(
                actor["leg_rig"],
                profile["personality"]
            )
        )

    actor_frames = 0
    leg_keyframes = 0
    maximum_root_error = 0.0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        for actor in actors:

            actor_id = actor["actor_id"]

            if actor_id not in engines:
                continue

            engine = engines[actor_id]

            root = actor["rig"]["root"]

            before = root.matrix_world.copy()

            result = engine.apply(
                strength=0.65,
                direction=0.0
            )

            for name, obj in engine.leg_rig.controllers.items():

                if name == "Leg_Pelvis_Controller":
                    continue

                if not all(
                    math.isfinite(v)
                    for v in obj.rotation_euler
                ):
                    raise RuntimeError(
                        "Invalid standing rotation"
                    )

                if not obj.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                ):
                    raise RuntimeError(
                        "Standing keyframe failed"
                    )

                leg_keyframes += 1

            bpy.context.view_layer.update()

            after = root.matrix_world

            error = max(
                abs(before[i][j] - after[i][j])
                for i in range(4)
                for j in range(4)
            )

            maximum_root_error = max(
                maximum_root_error,
                error
            )

            if error > 1e-5:
                raise RuntimeError(
                    "Standing layer modified root"
                )

            actor_frames += 1

    scene.frame_set(1)

    report = {
        "actors": len(engines),
        "frames": total,
        "actor_frames": actor_frames,
        "leg_keyframes": leg_keyframes,
        "maximum_root_error": maximum_root_error,
        "failed": 0
    }

    scene["production_standing"] = bool(engines)

    print("=" * 60)
    print("PRODUCTION STANDING SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper() + ":", value)

    return report

import bpy
import math

from multi_character_positioning_engine import (
    actor_bounds,
    detect_overlaps
)


def measure_animation_envelopes(scene, actors):

    envelopes = {}

    for actor in actors:

        envelopes[actor["actor_id"]] = {
            "minimum_x": float("inf"),
            "maximum_x": float("-inf")
        }

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for actor in actors:

            actor_id = actor["actor_id"]

            root = actor["rig"]["root"]

            bounds = actor_bounds(actor)

            root_x = root.matrix_world.translation.x

            minimum_x = (
                bounds["minimum"].x - root_x
            )

            maximum_x = (
                bounds["maximum"].x - root_x
            )

            envelope = envelopes[actor_id]

            envelope["minimum_x"] = min(
                envelope["minimum_x"],
                minimum_x
            )

            envelope["maximum_x"] = max(
                envelope["maximum_x"],
                maximum_x
            )

    scene.frame_set(scene.frame_start)

    for actor_id, envelope in envelopes.items():

        envelope["width"] = (
            envelope["maximum_x"]
            - envelope["minimum_x"]
        )

        if not (
            math.isfinite(envelope["width"])
            and envelope["width"] > 0
        ):
            raise RuntimeError(
                "Invalid animation envelope"
            )

        print(
            "ANIMATION ENVELOPE:",
            actor_id,
            envelope
        )

    return envelopes


def arrange_animation_safe(
    scene,
    actors,
    safety_gap=0.25
):

    actors = list(actors)

    if not actors:
        raise ValueError("No actors provided")

    if not (
        math.isfinite(safety_gap)
        and safety_gap >= 0
    ):
        raise ValueError("Invalid safety gap")

    for actor in actors:

        root = actor["rig"]["root"]

        if root.parent is not None:
            raise RuntimeError(
                "Expected independent root"
            )

        if root.animation_data is not None:
            raise RuntimeError(
                "Animated roots are not supported"
            )

    envelopes = measure_animation_envelopes(
        scene,
        actors
    )

    total_width = sum(
        envelope["width"]
        for envelope in envelopes.values()
    )

    total_width += (
        safety_gap * (len(actors) - 1)
    )

    cursor = -total_width / 2

    layout = []

    for actor in actors:

        actor_id = actor["actor_id"]

        envelope = envelopes[actor_id]

        root = actor["rig"]["root"]

        previous_x = root.location.x

        root.location.x = (
            cursor - envelope["minimum_x"]
        )

        layout.append({
            "actor_id": actor_id,
            "previous_x": previous_x,
            "corrected_x": root.location.x,
            "animation_width": envelope["width"]
        })

        cursor += (
            envelope["width"] + safety_gap
        )

    bpy.context.view_layer.update()

    print("ADAPTIVE LAYOUT WIDTH:", total_width)

    print("SAFETY GAP:", safety_gap)

    return layout


def verify_animation_spacing(scene, actors):

    collision_frames = []

    pair_checks = 0

    minimum_gap = float("inf")

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        overlaps = detect_overlaps(actors)

        if overlaps:

            collision_frames.append({
                "frame": frame,
                "pairs": overlaps
            })

        bounds = [
            actor_bounds(actor)
            for actor in actors
        ]

        for i in range(len(actors)):

            for j in range(i + 1, len(actors)):

                pair_checks += 1

                gap = (
                    bounds[j]["minimum"].x
                    - bounds[i]["maximum"].x
                )

                minimum_gap = min(
                    minimum_gap,
                    gap
                )

    scene.frame_set(scene.frame_start)

    return {
        "collision_frames": len(collision_frames),
        "collision_details": collision_frames,
        "pair_checks": pair_checks,
        "minimum_horizontal_gap": minimum_gap
    }

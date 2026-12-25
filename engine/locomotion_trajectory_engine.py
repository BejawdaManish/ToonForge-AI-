
import bpy
import math

from multi_character_positioning_engine import (
    actor_bounds
)


def measure_locomotion_trajectories(scene, actors):

    actors = list(actors)

    if not actors:
        raise ValueError("No actors provided")

    actor_ids = [
        actor["actor_id"]
        for actor in actors
    ]

    if len(set(actor_ids)) != len(actor_ids):
        raise ValueError("Duplicate actor IDs")

    original_frame = scene.frame_current

    trajectories = {
        aid: {}
        for aid in actor_ids
    }

    try:

        for frame in range(
            scene.frame_start,
            scene.frame_end + 1
        ):

            scene.frame_set(frame)

            bpy.context.view_layer.update()

            for actor in actors:

                aid = actor["actor_id"]

                root = actor["rig"]["root"]

                bounds = actor_bounds(actor)

                minimum = tuple(bounds["minimum"])
                maximum = tuple(bounds["maximum"])

                position = tuple(
                    root.matrix_world.translation
                )

                if not all(
                    math.isfinite(v)
                    for v in minimum + maximum + position
                ):
                    raise RuntimeError(
                        "Invalid trajectory geometry"
                    )

                if any(
                    a > b
                    for a, b in zip(minimum, maximum)
                ):
                    raise RuntimeError(
                        "Invalid trajectory bounds"
                    )

                trajectories[aid][frame] = {
                    "minimum_x": minimum[0],
                    "maximum_x": maximum[0],
                    "minimum_y": minimum[1],
                    "maximum_y": maximum[1],
                    "minimum_z": minimum[2],
                    "maximum_z": maximum[2],
                    "root_position": position
                }

    finally:

        scene.frame_set(original_frame)

        bpy.context.view_layer.update()

    return trajectories

import bpy
import math

from multi_character_positioning_engine import (
    actor_bounds,
    detect_overlaps
)


def verify_locomotion_spacing(
    scene,
    actors,
    safety_gap=0.25
):

    actors = list(actors)

    if not math.isfinite(safety_gap) or safety_gap < 0:
        raise ValueError("Invalid safety gap")

    collision_frames = []
    unsafe_frames = []

    pair_checks = 0

    minimum_gap = float("inf")
    minimum_x_gap = float("inf")

    closest_pair = None

    original_frame = scene.frame_current

    try:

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

                    a = bounds[i]
                    b = bounds[j]

                    gap_x = max(
                        a["minimum"].x - b["maximum"].x,
                        b["minimum"].x - a["maximum"].x
                    )

                    gap_y = max(
                        a["minimum"].y - b["maximum"].y,
                        b["minimum"].y - a["maximum"].y
                    )

                    horizontal_gap = math.hypot(
                        max(0.0, gap_x),
                        max(0.0, gap_y)
                    )

                    minimum_x_gap = min(
                        minimum_x_gap,
                        gap_x
                    )

                    details = {
                        "frame": frame,
                        "actors": [
                            actors[i]["actor_id"],
                            actors[j]["actor_id"]
                        ],
                        "gap_x": gap_x,
                        "gap_y": gap_y,
                        "horizontal_gap": horizontal_gap
                    }

                    if horizontal_gap < minimum_gap:

                        minimum_gap = horizontal_gap

                        closest_pair = details

                    if horizontal_gap < safety_gap - 0.0001:

                        unsafe_frames.append(details)

    finally:

        scene.frame_set(original_frame)

        bpy.context.view_layer.update()

    report = {
        "collision_frames": len(collision_frames),
        "collision_details": collision_frames,
        "pair_checks": pair_checks,
        "minimum_horizontal_gap": minimum_gap,
        "minimum_x_gap": minimum_x_gap,
        "unsafe_pair_frames": len(unsafe_frames),
        "unsafe_details": unsafe_frames,
        "closest_pair": closest_pair,
        "safety_gap": safety_gap,
        "locomotion_aware": True
    }

    print("=" * 60)
    print("LOCOMOTION SPACING SUMMARY")
    print("=" * 60)

    print("PAIR CHECKS:", pair_checks)
    print("COLLISION FRAMES:", len(collision_frames))
    print("UNSAFE PAIR FRAMES:", len(unsafe_frames))
    print("MINIMUM X GAP:", minimum_x_gap)
    print("MINIMUM HORIZONTAL GAP:", minimum_gap)
    print("CLOSEST PAIR:", closest_pair)

    return report

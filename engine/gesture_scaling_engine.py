import math

REFERENCE = {
    "shoulder_width": 0.8,
    "upper_arm": math.hypot(0.45, 0.45),
    "forearm": math.hypot(0.15, 0.4)
}

REFERENCE["total_arm"] = (
    REFERENCE["upper_arm"]
    + REFERENCE["forearm"]
)

SIDES = ("Left", "Right")


def clamp(value, minimum, maximum):

    return max(minimum, min(maximum, value))


def calculate_gesture_scales(proportions):

    scales = {}

    for side in SIDES:

        data = proportions["sides"][side]

        shoulder_scale = (
            REFERENCE["total_arm"]
            / data["total_arm"]
        )

        elbow_scale = (
            REFERENCE["forearm"]
            / data["forearm"]
        )

        wrist_scale = math.sqrt(elbow_scale)

        scales[side] = {
            "shoulder": clamp(
                shoulder_scale, 0.75, 1.25
            ),
            "elbow": clamp(
                elbow_scale, 0.75, 1.25
            ),
            "wrist": clamp(
                wrist_scale, 0.85, 1.15
            )
        }

    return scales


def adapt_rotation(rotation, scale, limit):

    return tuple(
        clamp(
            float(value) * scale,
            -limit,
            limit
        )
        for value in rotation
    )


def apply_adaptive_scaling(rig, scales):

    groups = [
        ("arms", "shoulder", 1.40),
        ("elbows", "elbow", 2.10),
        ("hands", "wrist", 0.70)
    ]

    for side in SIDES:

        for group, joint, limit in groups:

            controller = rig[group][side]

            controller.rotation_euler = adapt_rotation(
                controller.rotation_euler,
                scales[side][joint],
                limit
            )

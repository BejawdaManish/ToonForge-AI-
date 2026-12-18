import math


class AsymmetricGestureEngine:

    STYLES = {
        "balanced": (1.0, 1.0),
        "left_dominant": (1.0, 0.35),
        "right_dominant": (0.35, 1.0),
        "left_only": (1.0, 0.0),
        "right_only": (0.0, 1.0),
        "subtle": (0.4, 0.4)
    }

    SIDES = ("Left", "Right")

    @classmethod
    def get_weights(cls, style):

        if style not in cls.STYLES:
            raise ValueError(
                f"Unknown gesture style: {style}"
            )

        return dict(
            zip(cls.SIDES, cls.STYLES[style])
        )

    @classmethod
    def blend_weights(
        cls,
        outgoing,
        incoming,
        progress
    ):

        if not math.isfinite(progress):
            raise ValueError("Invalid progress")

        progress = max(
            0.0,
            min(1.0, progress)
        )

        # Quintic smootherstep.
        weight = progress ** 3 * (
            progress * (6 * progress - 15) + 10
        )

        start = cls.get_weights(outgoing)
        end = cls.get_weights(incoming)

        return {
            side: (
                start[side]
                + (end[side] - start[side]) * weight
            )
            for side in cls.SIDES
        }

    @classmethod
    def apply(
        cls,
        rest_pose,
        gesture_pose,
        controller_sides,
        style="balanced",
        strength=1.0,
        weights=None
    ):

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(
            0.0,
            min(1.0, strength)
        )

        if not rest_pose:
            raise ValueError("Empty pose")

        if not (
            rest_pose.keys()
            == gesture_pose.keys()
            == controller_sides.keys()
        ):
            raise ValueError("Controller mismatch")

        if weights is None:
            weights = cls.get_weights(style)

        if set(weights) != set(cls.SIDES):
            raise ValueError("Invalid side weights")

        for value in weights.values():

            if not math.isfinite(value):
                raise ValueError("Non-finite weight")

            if not 0.0 <= value <= 1.0:
                raise ValueError("Weight out of range")

        result = {}

        for name, base in rest_pose.items():

            target = gesture_pose[name]

            side = controller_sides[name]

            if side not in cls.SIDES:
                raise ValueError("Invalid controller side")

            if len(base) != 3 or len(target) != 3:
                raise ValueError("Invalid rotation")

            if not all(
                math.isfinite(v)
                for v in (*base, *target)
            ):
                raise ValueError("Non-finite rotation")

            weight = weights[side] * strength

            result[name] = tuple(
                a + (b - a) * weight
                for a, b in zip(base, target)
            )

        return result

import math


class ChestBreathingEngine:

    MAXIMUM_WIDTH_EXPANSION = 0.008
    MAXIMUM_DEPTH_EXPANSION = 0.018
    MAXIMUM_HEIGHT_EXPANSION = 0.004

    MAXIMUM_SHOULDER_LIFT = 0.35
    MAXIMUM_SHOULDER_OPENING = 0.20

    def evaluate(
        self,
        expansion,
        strength=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (expansion, strength)
        ):
            raise ValueError("Invalid chest breathing input")

        expansion = max(0.0, min(1.0, expansion))
        strength = max(0.0, min(1.0, strength))

        weight = expansion * strength

        width = (
            1.0 + self.MAXIMUM_WIDTH_EXPANSION * weight
        )

        depth = (
            1.0 + self.MAXIMUM_DEPTH_EXPANSION * weight
        )

        height = (
            1.0 + self.MAXIMUM_HEIGHT_EXPANSION * weight
        )

        lift = math.radians(
            self.MAXIMUM_SHOULDER_LIFT * weight
        )

        opening = math.radians(
            self.MAXIMUM_SHOULDER_OPENING * weight
        )

        return {
            "expansion": expansion,
            "strength": strength,
            "weight": weight,
            "chest_scale": (
                width,
                depth,
                height
            ),
            "left_shoulder_rotation": (
                lift,
                opening,
                0.0
            ),
            "right_shoulder_rotation": (
                lift,
                -opening,
                0.0
            )
        }

    def statistics(self):

        return {
            "chest_expansion": True,
            "shoulder_coordination": True,
            "symmetric_shoulder_offsets": True,
            "bounded_expansion": True,
            "geometry_application": False
        }

import math


class AnatomicalSittingPoseEngine:

    PROFILE_VERSION = 1

    MIN_KNEE_ANGLE = 65.0
    MAX_KNEE_ANGLE = 135.0
    PREFERRED_KNEE_ANGLE = 90.0

    @classmethod
    def plan_leg(
        cls,
        thigh_length,
        shin_length,
        ankle_height,
        hip_height
    ):

        values = (
            thigh_length,
            shin_length,
            ankle_height,
            hip_height
        )

        if not all(
            math.isfinite(v) and v > 0
            for v in values
        ):

            raise ValueError(
                "Invalid anatomical measurements"
            )

        # Horizontal thigh with a vertical
        # or moderately inclined lower leg.

        vertical = hip_height - ankle_height

        if vertical <= 0 or vertical > shin_length:

            return {
                "reachable": False,
                "reason": "incompatible_hip_height"
            }

        forward = math.sqrt(
            max(
                0.0,
                shin_length ** 2 - vertical ** 2
            )
        )

        knee_angle = math.degrees(
            math.atan2(vertical, forward)
        )

        hip = (0.0, hip_height)

        knee = (
            thigh_length,
            hip_height
        )

        ankle = (
            thigh_length + forward,
            ankle_height
        )

        compatible = (
            cls.MIN_KNEE_ANGLE
            <= knee_angle
            <= cls.MAX_KNEE_ANGLE
        )

        return {
            "reachable": compatible,
            "hip": hip,
            "knee": knee,
            "ankle": ankle,
            "knee_angle": knee_angle,
            "thigh_length": thigh_length,
            "shin_length": shin_length,
            "forward_foot_offset": ankle[0],
            "reason": (
                "compatible"
                if compatible
                else "knee_angle_limit"
            )
        }

    @classmethod
    def plan(
        cls,
        proportions,
        seat_height,
        hip_seat_offset=0.0
    ):

        if (
            not math.isfinite(seat_height)
            or seat_height <= 0
        ):

            raise ValueError("Invalid seat height")

        if (
            not math.isfinite(hip_seat_offset)
            or hip_seat_offset < 0
        ):

            raise ValueError("Invalid hip offset")

        hip_height = seat_height + hip_seat_offset

        legs = {}

        for side, leg in proportions["legs"].items():

            legs[side] = cls.plan_leg(
                leg["thigh_length"],
                leg["shin_length"],
                leg["ankle_to_sole"],
                hip_height
            )

        standing_height = sum(
            leg["standing_hip_height"]
            for leg in proportions["legs"].values()
        ) / len(proportions["legs"])

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actor": proportions["actor"],
            "seat_height": seat_height,
            "hip_height": hip_height,
            "hip_seat_offset": hip_seat_offset,
            "pelvis_vertical_offset": (
                hip_height - standing_height
            ),
            "hip_width": proportions["hip_width"],
            "legs": legs,
            "reachable": all(
                leg["reachable"]
                for leg in legs.values()
            ),
            "geometry_modified": False
        }

    @staticmethod
    def statistics():

        return {
            "proportion_aware": True,
            "segment_length_preservation": True,
            "knee_angle_validation": True,
            "pelvis_offset_calculation": True,
            "geometry_modified": False,
            "ik_application": False
        }

import math


class WalkingPelvisEngine:

    def __init__(
        self,
        leg_length,
        stance_width,
        lateral_ratio=0.22,
        vertical_ratio=0.025,
        lowering_ratio=0.045,
        tilt_degrees=2.5,
        twist_degrees=4.0
    ):

        values = (
            leg_length,
            stance_width,
            lateral_ratio,
            vertical_ratio,
            lowering_ratio,
            tilt_degrees,
            twist_degrees
        )

        if not all(
            math.isfinite(v) and v > 0
            for v in values
        ):
            raise ValueError("Invalid pelvis settings")

        if lateral_ratio > 0.5:
            raise ValueError("Excessive lateral movement")

        if vertical_ratio > 0.08:
            raise ValueError("Excessive vertical movement")

        if lowering_ratio > 0.15:
            raise ValueError("Excessive pelvis lowering")

        if tilt_degrees > 10.0:
            raise ValueError("Excessive pelvis tilt")

        if twist_degrees > 15.0:
            raise ValueError("Excessive pelvis twist")

        self.leg_length = float(leg_length)
        self.stance_width = float(stance_width)

        self.lateral_amplitude = (
            stance_width * lateral_ratio
        )

        self.vertical_amplitude = (
            leg_length * vertical_ratio
        )

        self.base_lowering = (
            leg_length * lowering_ratio
        )

        self.tilt = math.radians(tilt_degrees)
        self.twist = math.radians(twist_degrees)

    @classmethod
    def from_stride(cls, stride):

        return cls(
            leg_length=stride.leg_length,
            stance_width=stride.stance_width
        )

    def evaluate(
        self,
        walking_result,
        intensity=1.0
    ):

        if (
            not math.isfinite(intensity)
            or not 0.0 <= intensity <= 1.0
        ):
            raise ValueError("Invalid movement intensity")

        feet = walking_result["feet"]

        left = feet["Left"]
        right = feet["Right"]

        phase = float(left["phase"])

        if not 0.0 <= phase < 1.0:
            raise ValueError("Invalid walking phase")

        cycle = 2.0 * math.pi * phase

        # Shift toward the stance leg.
        transfer = -math.sin(
            cycle - math.pi * 0.1
        )

        lateral = (
            self.lateral_amplitude
            * transfer
            * intensity
        )

        # Two vertical oscillations per full stride.
        vertical_weight = (
            1.0 - math.cos(
                2.0 * cycle - math.pi * 0.4
            )
        ) * 0.5

        vertical = (
            -self.base_lowering
            + self.vertical_amplitude
            * vertical_weight
        ) * intensity

        tilt = (
            self.tilt
            * transfer
            * intensity
        )

        twist = (
            self.twist
            * math.cos(cycle)
            * intensity
        )

        right_weight = (
            0.5 + 0.5 * transfer * intensity
        )

        left_weight = 1.0 - right_weight

        if left["planted"] and right["planted"]:

            support = "double"

        elif left["planted"]:

            support = "Left"

        elif right["planted"]:

            support = "Right"

        else:

            raise RuntimeError(
                "Walking has no supporting foot"
            )

        return {
            "phase": phase,
            "support": support,
            "translation": (
                lateral,
                0.0,
                vertical
            ),
            "rotation": (
                0.0,
                tilt,
                twist
            ),
            "left_weight": left_weight,
            "right_weight": right_weight,
            "vertical_weight": vertical_weight,
            "transfer": transfer,
            "intensity": intensity
        }

    def statistics(self):

        return {
            "leg_length": self.leg_length,
            "stance_width": self.stance_width,
            "lateral_amplitude":
                self.lateral_amplitude,
            "vertical_amplitude":
                self.vertical_amplitude,
            "base_lowering":
                self.base_lowering,
            "tilt_degrees":
                math.degrees(self.tilt),
            "twist_degrees":
                math.degrees(self.twist),
            "vertical_oscillation": True,
            "lateral_weight_transfer": True,
            "pelvis_rotation": True,
            "adaptive_dimensions": True,
            "blender_independent": True
        }

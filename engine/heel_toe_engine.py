import math


class HeelToeEngine:

    def __init__(
        self,
        heel_angle=12.0,
        toe_angle=20.0,
        swing_angle=8.0
    ):

        for value in (
            heel_angle,
            toe_angle,
            swing_angle
        ):

            if (
                not math.isfinite(value)
                or not 0.0 <= value <= 35.0
            ):
                raise ValueError("Invalid foot angle")

        self.heel_angle = float(heel_angle)
        self.toe_angle = float(toe_angle)
        self.swing_angle = float(swing_angle)

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        return (
            value ** 3
            * (10.0 - 15.0 * value + 6.0 * value ** 2)
        )

    @classmethod
    def interpolate(cls, start, end, progress):

        return (
            start
            + (end - start) * cls.smooth(progress)
        )

    def evaluate_foot(self, foot):

        state = foot["state"]
        progress = float(foot["progress"])

        if (
            not math.isfinite(progress)
            or not 0.0 <= progress <= 1.0
        ):
            raise ValueError("Invalid foot progress")

        if state == "stance":

            if progress < 0.20:

                angle = self.interpolate(
                    -self.heel_angle,
                    0.0,
                    progress / 0.20
                )

                stage = "heel_strike"
                pivot = "heel"

            elif progress < 0.75:

                angle = 0.0
                stage = "flat_contact"
                pivot = "sole"

            else:

                angle = self.interpolate(
                    0.0,
                    self.toe_angle,
                    (progress - 0.75) / 0.25
                )

                stage = "toe_push_off"
                pivot = "toe"

        elif state == "swing":

            if progress < 0.50:

                angle = self.interpolate(
                    self.toe_angle,
                    -self.swing_angle,
                    progress / 0.50
                )

                stage = "early_swing"

            else:

                angle = self.interpolate(
                    -self.swing_angle,
                    -self.heel_angle,
                    (progress - 0.50) / 0.50
                )

                stage = "late_swing"

            pivot = "ankle"

        else:

            raise ValueError("Invalid foot state")

        return {
            "side": foot["side"],
            "state": state,
            "stage": stage,
            "pivot": pivot,
            "pitch_degrees": angle,
            "pitch_radians": math.radians(angle),
            "planted": state == "stance",
            "progress": progress
        }

    def evaluate(self, walking_result):

        return {
            side: self.evaluate_foot(foot)
            for side, foot
            in walking_result["feet"].items()
        }

    def statistics(self):

        return {
            "heel_angle": self.heel_angle,
            "toe_angle": self.toe_angle,
            "swing_angle": self.swing_angle,
            "heel_strike": True,
            "flat_contact": True,
            "toe_push_off": True,
            "smooth_swing_rotation": True,
            "pivot_selection": True,
            "physical_pivot_correction": False,
            "blender_independent": True
        }

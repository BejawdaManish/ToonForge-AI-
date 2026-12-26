import math


class NaturalGestureMotionEngine:

    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        result = p ** 3 * (p * (6 * p - 15) + 10)
        return max(0.0, min(1.0, result))

    @classmethod
    def evaluate(cls, t, duration=1.5):

        if not all(math.isfinite(v) for v in (t, duration)):
            raise ValueError("Invalid gesture timing")

        if t < 0 or duration <= 0:
            raise ValueError("Invalid gesture duration")

        p = min(1.0, t / duration)

        if p < 0.20:

            phase = "preparation"
            local = p / 0.20
            intensity = 0.25 * cls.smooth(local)

        elif p < 0.45:

            phase = "stroke"
            local = (p - 0.20) / 0.25

            intensity = (
                0.25 + 0.75 * cls.smooth(local)
            )

        elif p < 0.70:

            phase = "hold"
            local = (p - 0.45) / 0.25

            intensity = (
                1.0 - 0.08 * math.sin(math.pi * local) ** 2
            )

        else:

            phase = "recovery"
            local = (p - 0.70) / 0.30

            intensity = 1.0 - cls.smooth(local)

        return {
            "phase": phase,
            "progress": p,
            "intensity": intensity,
            "shoulder_weight": intensity,
            "elbow_weight": intensity ** 1.10,
            "wrist_weight": intensity ** 1.25
        }

    @classmethod
    def statistics(cls):

        return {
            "motion_phases": 4,
            "smooth_preparation": True,
            "expressive_stroke": True,
            "controlled_hold": True,
            "smooth_recovery": True,
            "joint_specific_weights": True,
            "external_api_required": False
        }

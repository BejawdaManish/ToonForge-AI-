import math


class NaturalSwingFootEngine:

    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        return p ** 3 * (
            10.0 - 15.0 * p + 6.0 * p ** 2
        )

    @classmethod
    def evaluate(cls, progress):

        if not math.isfinite(progress):
            raise ValueError("Invalid swing progress")

        p = max(0.0, min(1.0, progress))

        if p < 0.20:

            pitch = 8.0 * cls.smooth(p / 0.20)

        elif p < 0.50:

            pitch = 8.0 * (
                1.0 - cls.smooth((p - 0.20) / 0.30)
            )

        elif p < 0.80:

            pitch = -10.0 * cls.smooth(
                (p - 0.50) / 0.30
            )

        else:

            pitch = -10.0 * (
                1.0 - cls.smooth((p - 0.80) / 0.20)
            )

        return {
            "progress": p,
            "pitch_degrees": pitch,
            "pitch_radians": math.radians(pitch)
        }

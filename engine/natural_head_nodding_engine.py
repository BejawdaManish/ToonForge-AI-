import math


class NaturalHeadNoddingEngine:

    MAXIMUM_PITCH = 12.0
    MAXIMUM_YAW = 4.0
    MAXIMUM_ROLL = 5.0

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        return value ** 3 * (
            10.0 - 15.0 * value + 6.0 * value ** 2
        )

    @classmethod
    def evaluate(
        cls,
        elapsed,
        duration=0.8,
        strength=1.0,
        nod_count=1,
        asymmetry=0.0
    ):

        if not all(
            math.isfinite(v)
            for v in (
                elapsed,
                duration,
                strength,
                asymmetry
            )
        ):
            raise ValueError("Invalid nodding values")

        if elapsed < 0 or duration <= 0:
            raise ValueError("Invalid nodding timing")

        if nod_count not in (1, 2):
            raise ValueError("Invalid nod count")

        strength = max(0.0, min(1.0, strength))
        asymmetry = max(-1.0, min(1.0, asymmetry))

        progress = min(1.0, elapsed / duration)

        envelope = (
            cls.smooth(progress / 0.15)
            * cls.smooth((1.0 - progress) / 0.20)
        )

        cycle = progress * nod_count

        pulse = math.sin(math.pi * cycle) ** 2

        pitch = (
            cls.MAXIMUM_PITCH
            * strength
            * envelope
            * pulse
        )

        yaw = (
            cls.MAXIMUM_YAW
            * asymmetry
            * strength
            * envelope
            * pulse
        )

        roll = (
            cls.MAXIMUM_ROLL
            * asymmetry
            * strength
            * envelope
            * pulse
        )

        return {
            "active": 0.0 < progress < 1.0,
            "progress": progress,
            "envelope": envelope,
            "nod_count": nod_count,
            "rotation_degrees": (
                pitch, yaw, roll
            ),
            "rotation_radians": tuple(
                math.radians(v)
                for v in (pitch, yaw, roll)
            )
        }

    @classmethod
    def statistics(cls):

        return {
            "natural_nodding": True,
            "single_nod": True,
            "double_nod": True,
            "smooth_attack": True,
            "smooth_recovery": True,
            "asymmetric_motion": True,
            "external_api_required": False
        }

import math


class NaturalShoulderMotionEngine:

    SIDES = ("Left", "Right")

    ROLE_AMPLITUDES = {
        "idle": 0.8,
        "listener": 1.4,
        "speaker": 2.5
    }

    LIMIT = 1.40

    @classmethod
    def evaluate(
        cls,
        t,
        role="idle",
        strength=1.0,
        gesture_activity=0.0,
        side="Right"
    ):

        if role not in cls.ROLE_AMPLITUDES:
            raise ValueError("Invalid shoulder role")

        if side not in cls.SIDES:
            raise ValueError("Invalid shoulder side")

        if not all(
            math.isfinite(v)
            for v in (t, strength, gesture_activity)
        ):
            raise ValueError("Invalid shoulder input")

        if t < 0:
            raise ValueError("Invalid shoulder time")

        strength = max(0.0, min(1.0, strength))

        activity = max(
            0.0,
            min(1.0, gesture_activity)
        )

        sign = -1.0 if side == "Left" else 1.0

        phase = 0.35 if side == "Left" else 0.0

        amplitude = (
            cls.ROLE_AMPLITUDES[role]
            * strength
            * (1.0 - activity)
        )

        forward = (
            amplitude
            * math.sin(t * 1.2 + phase)
        )

        lateral = (
            sign
            * amplitude
            * 0.45
            * math.sin(t * 0.85 + phase)
        )

        twist = (
            sign
            * amplitude
            * 0.30
            * math.sin(t * 0.65 + phase)
        )

        return tuple(
            math.radians(value)
            for value in (forward, lateral, twist)
        )

    @classmethod
    def combine(cls, baseline, offset):

        if len(baseline) != 3 or len(offset) != 3:
            raise ValueError("Invalid shoulder rotation")

        if not all(
            math.isfinite(v)
            for v in (*baseline, *offset)
        ):
            raise ValueError("Invalid shoulder rotation")

        return tuple(
            max(
                -max(cls.LIMIT, abs(base)),
                min(
                    max(cls.LIMIT, abs(base)),
                    base + delta
                )
            )
            for base, delta in zip(baseline, offset)
        )

    @classmethod
    def statistics(cls):

        return {
            "supported_roles": len(cls.ROLE_AMPLITUDES),
            "shoulder_controllers": 2,
            "asymmetric_motion": True,
            "gesture_protection": True,
            "additive_rotation": True,
            "external_api_required": False
        }

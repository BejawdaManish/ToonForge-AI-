import math


class TorsoMotionEngine:

    LIMITS = (6.0, 5.0, 8.0)

    MOTIONS = {
        "idle": (0.4, 0.5, 0.3),
        "talking": (2.0, 1.5, 2.5),
        "happy": (2.5, 2.0, 3.0),
        "angry": (4.0, 1.0, 3.5),
        "sad": (3.0, 0.5, 0.5),
        "confused": (1.0, 3.5, 2.0),
        "surprised": (-3.0, 1.0, 1.0),
        "listen_neutral": (1.0, 0.5, 0.5),
        "listen_happy": (1.5, 1.0, 1.0),
        "listen_confused": (1.0, 2.5, 1.0),
        "listen_surprised": (-2.0, 0.5, 1.0),
        "listen_defensive": (-1.5, 1.0, 2.0),
        "listen_sad": (1.5, 0.5, 0.5)
    }

    @classmethod
    def evaluate(
        cls,
        motion,
        t,
        strength=1.0,
        speed=1.0
    ):

        if motion not in cls.MOTIONS:
            raise ValueError("Unknown torso motion")

        if not all(
            math.isfinite(v)
            for v in (t, strength, speed)
        ):
            raise ValueError("Non-finite input")

        if t < 0 or speed <= 0:
            raise ValueError("Invalid time or speed")

        strength = max(0.0, min(1.0, strength))

        t *= speed

        forward, sideways, twist = cls.MOTIONS[motion]

        rotation = (
            forward * (0.7 + 0.3 * math.sin(t * 1.4)),
            sideways * math.sin(t * 1.1),
            twist * math.sin(t * 0.9)
        )

        return tuple(
            math.radians(
                max(-limit, min(limit, value * strength))
            )
            for value, limit in zip(
                rotation,
                cls.LIMITS
            )
        )

    @classmethod
    def blend(cls, outgoing, incoming, progress):

        if not math.isfinite(progress):
            raise ValueError("Invalid progress")

        if len(outgoing) != 3 or len(incoming) != 3:
            raise ValueError("Invalid rotation")

        if not all(
            math.isfinite(v)
            for v in (*outgoing, *incoming)
        ):
            raise ValueError("Invalid rotation values")

        p = max(0.0, min(1.0, progress))

        weight = p ** 3 * (
            p * (6 * p - 15) + 10
        )

        return tuple(
            a + (b - a) * weight
            for a, b in zip(outgoing, incoming)
        )

import math


class NaturalListenerBodyLanguageEngine:

    PROFILES = {
        "listen_neutral":   (1.5, 0.0, 0.5, 0.5),
        "listen_happy":     (2.0, 0.5, 1.0, 1.5),
        "listen_confused":  (1.0, -2.0, 1.0, 1.0),
        "listen_defensive": (-2.5, 0.5, 1.5, -1.0),
        "listen_surprised": (-3.0, 0.0, 0.5, 2.0),
        "listen_sad":       (2.5, 0.5, 0.0, -1.5)
    }

    TORSO_LIMITS = (4.0, 3.0, 3.0)
    SHOULDER_LIMIT = 3.0

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        return value ** 3 * (
            10.0 - 15.0 * value + 6.0 * value ** 2
        )

    @classmethod
    def evaluate(
        cls,
        motion,
        progress,
        strength=1.0,
        role="listener"
    ):

        if motion not in cls.PROFILES:
            raise ValueError("Invalid listener motion")

        if role not in ("speaker", "listener", "idle"):
            raise ValueError("Invalid role")

        if not all(
            math.isfinite(v)
            for v in (progress, strength)
        ):
            raise ValueError("Invalid reaction values")

        progress = max(0.0, min(1.0, progress))
        strength = max(0.0, min(1.0, strength))

        if role != "listener":
            strength = 0.0

        envelope = (
            cls.smooth(progress / 0.30)
            * cls.smooth((1.0 - progress) / 0.35)
        )

        pitch, roll, twist, shoulder = cls.PROFILES[motion]

        weight = strength * envelope

        torso = tuple(
            max(-limit, min(limit, value * weight))
            for value, limit in zip(
                (pitch, roll, twist),
                cls.TORSO_LIMITS
            )
        )

        shoulder_weight = max(
            -cls.SHOULDER_LIMIT,
            min(
                cls.SHOULDER_LIMIT,
                shoulder * weight
            )
        )

        left_shoulder = (
            shoulder_weight * 0.35,
            -shoulder_weight,
            0.0
        )

        right_shoulder = (
            shoulder_weight * 0.35,
            shoulder_weight,
            0.0
        )

        return {
            "role": role,
            "motion": motion,
            "active": weight > 0.0,
            "progress": progress,
            "weight": weight,
            "torso_degrees": torso,
            "torso_rotation": tuple(
                math.radians(v) for v in torso
            ),
            "shoulder_rotations": {
                "Left": tuple(
                    math.radians(v)
                    for v in left_shoulder
                ),
                "Right": tuple(
                    math.radians(v)
                    for v in right_shoulder
                )
            }
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_reactions": len(cls.PROFILES),
            "natural_torso_reactions": True,
            "coordinated_shoulders": True,
            "smooth_recovery": True,
            "speaker_protection": True,
            "idle_protection": True,
            "direct_pelvis_modification": False,
            "direct_foot_modification": False,
            "external_api_required": False
        }

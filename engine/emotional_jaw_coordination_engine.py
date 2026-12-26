import math


class EmotionalJawCoordinationEngine:

    PROFILE_VERSION = 1

    # Jaw activity, facial coordination.
    PROFILES = {
        "neutral":   (0.45, 0.30),
        "talking":   (0.45, 0.30),
        "happy":     (0.60, 0.65),
        "sad":       (0.30, 0.35),
        "angry":     (0.75, 0.70),
        "confused":  (0.40, 0.50),
        "surprised": (0.85, 0.80)
    }

    PERSONALITIES = {
        "friendly": 0.90,
        "energetic": 1.20,
        "confident": 0.85,
        "intelligent": 0.80,
        "calm": 0.55,
        "strict": 0.65,
        "adventurous": 1.10
    }

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    @classmethod
    def evaluate(
        cls,
        pose,
        personality,
        emotion="neutral",
        intensity=0.5,
        strength=1.0,
        speaking=True,
        enabled=True
    ):

        if len(pose) != 2:
            raise ValueError("Invalid mouth pose")

        width, opening = pose

        if not all(
            math.isfinite(v)
            for v in (
                width,
                opening,
                intensity,
                strength
            )
        ):
            raise ValueError("Invalid coordination input")

        if width <= 0 or opening <= 0:
            raise ValueError("Invalid mouth dimensions")

        if personality not in cls.PERSONALITIES:
            raise ValueError("Unknown personality")

        strength = max(0.0, min(1.0, strength))

        intensity = max(0.0, min(1.0, intensity))

        result = {
            "profile_version": cls.PROFILE_VERSION,
            "mouth_pose": tuple(pose),
            "jaw_activity": 0.0,
            "facial_coordination": 0.0,
            "active": False
        }

        if (
            not enabled
            or not speaking
            or strength == 0.0
            or opening <= 0.10
        ):
            return result

        jaw_gain, facial_gain = cls.PROFILES.get(
            emotion,
            cls.PROFILES["neutral"]
        )

        articulation = cls.smoothstep(
            (opening - 0.10) / 1.55
        )

        energy = 0.35 + 0.65 * intensity

        personality_gain = cls.PERSONALITIES[
            personality
        ]

        gain = (
            strength
            * articulation
            * personality_gain
            * energy
        )

        result["jaw_activity"] = min(
            1.0,
            jaw_gain * gain
        )

        result["facial_coordination"] = min(
            1.0,
            facial_gain * gain
        )

        result["active"] = True

        return result

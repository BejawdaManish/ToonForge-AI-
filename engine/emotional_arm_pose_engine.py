import math

from emotion_gesture_profile_engine import EmotionGestureProfile


class EmotionalArmPoseEngine:

    LIMITS = {
        "shoulder": 1.40,
        "elbow": 2.10,
        "wrist": 0.70
    }

    @classmethod
    def evaluate(
        cls,
        joint,
        baseline,
        offset,
        emotion="neutral",
        strength=1.0,
        profile=None
    ):

        if joint not in cls.LIMITS:
            raise ValueError("Unsupported arm joint")

        if len(baseline) != 3 or len(offset) != 3:
            raise ValueError("Invalid rotation dimensions")

        if not all(
            math.isfinite(v)
            for v in (*baseline, *offset)
        ):
            raise ValueError("Invalid rotation")

        if profile is None:
            profile = EmotionGestureProfile.evaluate(
                emotion,
                strength
            )

        intensity = profile["gesture_intensity"]

        relaxation = profile["shoulder_relaxation"]

        if joint == "shoulder":

            resting_multiplier = relaxation
            motion_multiplier = intensity

        elif joint == "elbow":

            resting_multiplier = (
                1.0 + (relaxation - 1.0) * 0.5
            )

            motion_multiplier = intensity

        else:

            resting_multiplier = 1.0

            motion_multiplier = (
                intensity
                * profile["hand_openness"]
            )

        limit = cls.LIMITS[joint]

        rotation = tuple(
            max(
                -limit,
                min(
                    limit,
                    base * resting_multiplier
                    + delta * motion_multiplier
                )
            )
            for base, delta in zip(
                baseline,
                offset
            )
        )

        return {
            "rotation": rotation,
            "resting_multiplier": resting_multiplier,
            "motion_multiplier": motion_multiplier,
            "joint": joint,
            "preserve_lower_body": True
        }

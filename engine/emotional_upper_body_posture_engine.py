import math

from emotion_posture_profile_engine import EmotionPostureProfile
from torso_motion_engine import TorsoMotionEngine


class EmotionalUpperBodyPostureEngine:

    SHOULDER_LIMIT = 1.40

    @classmethod
    def evaluate(
        cls,
        torso_rotation,
        left_shoulder,
        right_shoulder,
        emotion="neutral",
        strength=1.0,
        profile=None
    ):

        if profile is None:
            profile = EmotionPostureProfile.evaluate(
                emotion,
                strength
            )

        for rotation in (
            torso_rotation,
            left_shoulder,
            right_shoulder
        ):

            if len(rotation) != 3:
                raise ValueError("Invalid rotation")

            if not all(math.isfinite(v) for v in rotation):
                raise ValueError("Non-finite rotation")

        forward = profile["forward_lean_degrees"]
        lateral = profile["lateral_lean_degrees"]
        opening = profile["shoulder_opening_degrees"]

        if not all(
            math.isfinite(v)
            for v in (forward, lateral, opening)
        ):
            raise ValueError("Invalid posture profile")

        if not (
            -5.0 <= forward <= 6.0
            and -4.0 <= lateral <= 4.0
            and -4.0 <= opening <= 5.0
        ):
            raise ValueError("Posture profile outside limits")

        if forward == lateral == opening == 0.0:

            return {
                "torso_rotation": tuple(torso_rotation),
                "left_shoulder": tuple(left_shoulder),
                "right_shoulder": tuple(right_shoulder),
                "modified": False
            }

        offsets = (
            math.radians(forward),
            math.radians(lateral),
            0.0
        )

        torso = tuple(
            max(
                -max(abs(base), math.radians(limit)),
                min(
                    max(abs(base), math.radians(limit)),
                    base + offset
                )
            )
            for base, offset, limit in zip(
                torso_rotation,
                offsets,
                TorsoMotionEngine.LIMITS
            )
        )

        shoulders = {}

        for side, rotation, sign in (
            ("left", left_shoulder, -1.0),
            ("right", right_shoulder, 1.0)
        ):

            values = list(rotation)

            limit = max(
                abs(values[1]),
                cls.SHOULDER_LIMIT
            )

            values[1] = max(
                -limit,
                min(
                    limit,
                    values[1] + sign * math.radians(opening)
                )
            )

            shoulders[side] = tuple(values)

        return {
            "torso_rotation": torso,
            "left_shoulder": shoulders["left"],
            "right_shoulder": shoulders["right"],
            "modified": (
                torso != tuple(torso_rotation)
                or shoulders["left"] != tuple(left_shoulder)
                or shoulders["right"] != tuple(right_shoulder)
            ),
            "preserve_lower_body": True
        }

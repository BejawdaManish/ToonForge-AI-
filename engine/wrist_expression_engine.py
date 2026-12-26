import math
import os


class WristExpressionEngine:

    # Flexion, lateral movement, twist in degrees.
    PROFILES = {
        "wave": (4, 12, 3),
        "goodbye_wave": (3, 10, 3),
        "open_palms": (8, 4, 12),
        "explaining": (6, 5, 8),
        "pointing": (2, 1, 0),
        "affirmative": (5, 3, 2),
        "defensive": (8, 3, 6),
        "shrug": (5, 6, 12),
        "celebration": (8, 6, 5),
        "raised_hands": (6, 4, 8),
        "emphatic": (8, 4, 4),
        "apologetic": (3, 2, 5),
        "appreciation": (4, 3, 6),
        "relaxed": (1, 1, 1),
        "conversational": (5, 4, 6)
    }

    @classmethod
    def evaluate(
        cls,
        gesture,
        progress,
        strength=1.0,
        side="Right"
    ):

        if gesture not in cls.PROFILES:
            raise ValueError("Unsupported gesture")

        if side not in ("Left", "Right"):
            raise ValueError("Invalid hand side")

        if not all(
            math.isfinite(v)
            for v in (progress, strength)
        ):
            raise ValueError("Invalid wrist input")

        progress = max(0.0, min(1.0, progress))
        strength = max(0.0, min(1.0, strength))

        flexion, lateral, twist = cls.PROFILES[gesture]

        sign = -1.0 if side == "Left" else 1.0

        envelope = math.sin(math.pi * progress) ** 2

        follow_through = math.sin(
            2.0 * math.pi * progress
        )

        if (
            os.getenv(
                "TOONFORGE_NATURAL_WRIST_COORDINATION", "0"
            ) == "1"
            and gesture != "pointing"
        ):

            # Wrist motion follows the main arm movement.
            delay = 0.04

            wrist_progress = max(
                0.0,
                min(
                    1.0,
                    (progress - delay) / (1.0 - delay)
                )
            )

            envelope = (
                math.sin(math.pi * wrist_progress) ** 2
            )

            follow_through = (
                0.80 * math.sin(
                    2.0 * math.pi * wrist_progress
                )
                + 0.20 * math.sin(
                    4.0 * math.pi * wrist_progress
                )
            )

            # Preserve exact start and end poses.
            if progress <= 0.0 or progress >= 1.0:
                envelope = 0.0
                follow_through = 0.0

        gain = envelope * strength

        rotation = (
            math.radians(
                flexion * gain
            ),

            math.radians(
                lateral * follow_through * gain * sign
            ),

            math.radians(
                twist * gain * sign
            )
        )

        return tuple(
            max(-0.35, min(0.35, value))
            for value in rotation
        )

    @classmethod
    def statistics(cls):

        return {
            "supported_gestures": len(cls.PROFILES),
            "supported_hands": 2,
            "rotation_axes": 3,
            "mirrored_motion": True,
            "smooth_follow_through": True
        }

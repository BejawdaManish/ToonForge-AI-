import math
import os


class FullBodyMotionCoordinationEngine:

    MODES = ("stand", "walk", "turn")

    TRANSITION_DURATION = 0.35

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        return value ** 3 * (
            value * (value * 6.0 - 15.0) + 10.0
        )

    @classmethod
    def evaluate(
        cls,
        mode,
        elapsed,
        duration,
        previous_mode=None,
        next_mode=None
    ):

        if mode not in cls.MODES:
            raise ValueError("Invalid movement mode")

        for adjacent in (previous_mode, next_mode):

            if adjacent is not None and adjacent not in cls.MODES:
                raise ValueError("Invalid adjacent mode")

        if not all(
            math.isfinite(v)
            for v in (elapsed, duration)
        ):
            raise ValueError("Invalid movement timing")

        if duration <= 0 or elapsed < 0:
            raise ValueError("Invalid segment duration")

        elapsed = min(elapsed, duration)

        refined = (
            os.getenv(
                "TOONFORGE_REFINED_TRANSITIONS", "0"
            ) == "1"
        )

        transition_duration = (
            0.50 if refined
            else cls.TRANSITION_DURATION
        )

        transition = min(
            transition_duration,
            duration * 0.5
        )

        entry = 1.0
        exit_weight = 1.0

        if previous_mode is not None and previous_mode != mode:

            entry = cls.smooth(
                elapsed / transition
            )

        if next_mode is not None and next_mode != mode:

            exit_weight = cls.smooth(
                (duration - elapsed) / transition
            )

        envelope = min(entry, exit_weight)

        standing = envelope if mode == "stand" else 0.0

        return {
            "mode": mode,
            "progress": elapsed / duration,
            "entry_weight": entry,
            "exit_weight": exit_weight,
            "transition_weight": envelope,
            "standing_weight": standing,
            "weight_shift_weight": standing,
            "pelvis_overlay_weight": standing,
            "walking_weight": float(mode == "walk"),
            "turning_weight": float(mode == "turn"),
            "double_foot_lock": mode == "stand",
            "preserve_root": True,
            "preserve_dialogue": True,
            "preserve_facial_animation": True
        }

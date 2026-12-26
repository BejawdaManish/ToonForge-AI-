import math


class NaturalAnimationTimingEngine:

    PROFILES = {
        "energetic": 0.18,
        "confident": 0.10,
        "friendly": 0.05,
        "intelligent": -0.08,
        "calm": -0.18,
        "strict": -0.12,
        "adventurous": 0.15
    }

    @classmethod
    def evaluate(
        cls,
        elapsed,
        duration,
        personality,
        role="speaker",
        strength=1.0
    ):

        if not math.isfinite(elapsed):
            raise ValueError("Invalid elapsed time")

        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Invalid duration")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(0.0, min(1.0, strength))

        progress = max(
            0.0, min(1.0, elapsed / duration)
        )

        bias = cls.PROFILES.get(
            personality, 0.0
        )

        role_weight = {
            "speaker": 1.0,
            "listener": 0.5,
            "idle": 0.0
        }.get(role, 0.0)

        bias *= role_weight * strength

        envelope = (
            16.0
            * progress ** 2
            * (1.0 - progress) ** 2
        )

        adjusted = max(
            0.0,
            min(
                1.0,
                progress + bias * envelope
            )
        )

        return {
            "original_progress": progress,
            "adjusted_progress": adjusted,
            "adjusted_time": adjusted * duration,
            "duration": duration,
            "timing_bias": bias
        }

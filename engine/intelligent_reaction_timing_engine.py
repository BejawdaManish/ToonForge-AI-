import math


class IntelligentReactionTimingEngine:

    CONTEXTS = {
        "listen_neutral":   (0.35, 0.85, 1),
        "listen_happy":     (0.20, 1.10, 2),
        "listen_confused":  (0.45, 1.00, 1),
        "listen_defensive": (0.25, 0.70, 0),
        "listen_surprised": (0.12, 0.65, 0),
        "listen_sad":       (0.50, 1.20, 1)
    }

    MINIMUM_DURATION = 0.35

    @classmethod
    def schedule(
        cls,
        motion,
        dialogue_duration,
        motion_speed=1.0
    ):

        if motion not in cls.CONTEXTS:
            raise ValueError("Invalid reaction motion")

        if not all(
            math.isfinite(v) and v > 0
            for v in (dialogue_duration, motion_speed)
        ):
            raise ValueError("Invalid reaction timing")

        delay, duration, nod_count = cls.CONTEXTS[motion]

        delay = min(
            delay / motion_speed,
            dialogue_duration * 0.35
        )

        available = max(
            0.0,
            dialogue_duration - delay - 0.08
        )

        duration = min(
            duration / motion_speed,
            available
        )

        scheduled = duration >= cls.MINIMUM_DURATION

        if not scheduled:
            duration = 0.0
            nod_count = 0

        elif nod_count == 2 and duration < 0.90:
            nod_count = 1

        return {
            "motion": motion,
            "scheduled": scheduled,
            "delay": delay,
            "duration": duration,
            "start": delay,
            "end": delay + duration,
            "nod_count": nod_count
        }

    @classmethod
    def evaluate(cls, schedule, elapsed):

        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Invalid elapsed time")

        active = (
            schedule["scheduled"]
            and schedule["start"] <= elapsed < schedule["end"]
        )

        local_time = (
            elapsed - schedule["start"]
            if active else 0.0
        )

        progress = (
            local_time / schedule["duration"]
            if active else 0.0
        )

        weight = (
            math.sin(math.pi * progress) ** 2
            if active else 0.0
        )

        return {
            **schedule,
            "active": active,
            "local_time": local_time,
            "progress": progress,
            "weight": weight
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_contexts": len(cls.CONTEXTS),
            "adaptive_delay": True,
            "adaptive_duration": True,
            "short_dialogue_protection": True,
            "adaptive_nod_count": True,
            "smooth_reaction_envelope": True,
            "external_api_required": False
        }

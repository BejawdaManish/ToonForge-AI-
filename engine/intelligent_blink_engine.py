import math
import random


class IntelligentBlinkEngine:

    # Average interval, blink duration.
    PROFILES = {
        "friendly":    (3.4, 0.24),
        "energetic":   (2.6, 0.20),
        "confident":   (4.2, 0.24),
        "intelligent": (3.6, 0.26),
        "calm":        (4.8, 0.30),
        "strict":      (4.5, 0.22),
        "adventurous": (3.0, 0.22),
    }

    ROLE_INTERVALS = {
        "speaker": 0.90,
        "listener": 1.15,
        "idle": 1.0,
    }

    EMOTION_INTERVALS = {
        "neutral": 1.0,
        "talking": 1.0,
        "happy": 0.90,
        "angry": 1.10,
        "sad": 0.85,
        "confused": 0.80,
        "surprised": 1.30,
    }

    def __init__(self, personality, seed=0):

        if personality not in self.PROFILES:
            raise ValueError("Unknown blink personality")

        self.interval, self.duration = (
            self.PROFILES[personality]
        )

        self.random = random.Random(seed)

        self.next_blink = self.random.uniform(0.6, 1.8)
        self.active_start = None
        self.previous_time = -1.0

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    def evaluate(
        self,
        time,
        role="idle",
        emotion="neutral"
    ):

        if not math.isfinite(time) or time < 0:
            raise ValueError("Invalid blink time")

        if time < self.previous_time:
            raise ValueError("Blink time must be monotonic")

        if role not in self.ROLE_INTERVALS:
            raise ValueError("Invalid blink role")

        self.previous_time = time

        if self.active_start is None:

            if time < self.next_blink:
                return 1.0

            self.active_start = time

        elapsed = time - self.active_start

        progress = elapsed / self.duration

        if progress >= 1.0:

            self.active_start = None

            interval = (
                self.interval
                * self.ROLE_INTERVALS[role]
                * self.EMOTION_INTERVALS.get(emotion, 1.0)
                * self.random.uniform(0.75, 1.25)
            )

            self.next_blink = time + max(1.2, interval)

            return 1.0

        if progress < 0.40:

            closure = self.smoothstep(progress / 0.40)

        elif progress < 0.50:

            closure = 1.0

        else:

            closure = 1.0 - self.smoothstep(
                (progress - 0.50) / 0.50
            )

        return max(0.07, min(1.0, 1.0 - 0.93 * closure))

import math

from personality_body_language_engine import (
    PersonalityBodyLanguageEngine
)


class PersonalityMovementTimingEngine:

    def __init__(self, profile):

        self.profile = profile

        self.body_language = (
            PersonalityBodyLanguageEngine(
                profile
            )
        )


    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        return p ** 3 * (
            p * (6 * p - 15) + 10
        )


    def schedule(
        self,
        base_duration=1.5,
        role="speaker",
        strength=1.0
    ):

        base_duration = float(
            base_duration
        )

        if (
            not math.isfinite(base_duration)
            or base_duration <= 0.0
        ):

            raise ValueError(
                "Invalid base duration"
            )

        config = self.body_language.evaluate(
            role,
            strength
        )

        speed = config["motion_speed"]

        duration = base_duration / speed

        if (
            not math.isfinite(duration)
            or duration <= 0.0
        ):

            raise ValueError(
                "Invalid effective duration"
            )

        transition = min(
            config["transition_duration"],
            duration * 0.25
        )

        return {
            "personality":
                self.profile.type,

            "role":
                role,

            "base_duration":
                base_duration,

            "duration":
                duration,

            "motion_speed":
                speed,

            "transition_duration":
                transition,

            "entry_end":
                transition,

            "exit_start":
                duration - transition,

            "enabled":
                config["gesture_strength"] > 0.0
        }


    def evaluate(
        self,
        t,
        base_duration=1.5,
        role="speaker",
        strength=1.0
    ):

        t = float(t)

        if (
            not math.isfinite(t)
            or t < 0.0
        ):

            raise ValueError(
                "Invalid animation time"
            )

        schedule = self.schedule(
            base_duration,
            role,
            strength
        )

        duration = schedule["duration"]

        transition = schedule[
            "transition_duration"
        ]

        progress = max(
            0.0,
            min(1.0, t / duration)
        )

        if t >= duration:

            phase = "complete"
            envelope = 0.0

        elif t < transition:

            phase = "entry"

            envelope = self.smooth(
                t / transition
            )

        elif t > duration - transition:

            phase = "exit"

            envelope = self.smooth(
                (duration - t) / transition
            )

        else:

            phase = "active"
            envelope = 1.0

        if not schedule["enabled"]:

            envelope = 0.0

        return {
            **schedule,

            "time":
                t,

            "progress":
                progress,

            "phase":
                phase,

            "envelope":
                envelope,

            "local_time":
                min(t, duration),

            "completed":
                t >= duration
        }


    def statistics(self):

        return {
            "personality":
                self.profile.type,

            "supported_roles":
                2,

            "supported_phases":
                4,

            "smooth_entry":
                True,

            "smooth_exit":
                True,

            "adaptive_transition_duration":
                True,

            "external_api_required":
                False
        }

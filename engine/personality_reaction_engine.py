import math

from head_motion_scheduler import HeadMotionScheduler


class PersonalityReactionEngine:

    def __init__(self, profile, speaker, story, timeline):

        self.profile = profile

        self.speaker = speaker

        self.enabled = profile.enabled(
            "listener_reactions"
        )

        self.reaction_strength = (
            profile.reaction_intensity
            if self.enabled else 0.0
        )

        self.reaction_delay = (
            0.20 / profile.motion_speed
        )

        self.reaction_duration = (
            1.20 / profile.motion_speed
        )

        self.scheduler = HeadMotionScheduler(
            speaker,
            story,
            timeline,
            reaction_delay=self.reaction_delay,
            reaction_duration=self.reaction_duration,
            transition_duration=0.25,
            reaction_strength=self.reaction_strength
        )

    def evaluate(self, t):

        state = dict(
            self.scheduler.evaluate(t)
        )

        segment = self.scheduler.select(t)

        if state["role"] == "listener" and not self.enabled:

            state["role"] = "idle"
            state["motion"] = "idle"
            state["weight"] = 0.0

            segment = None

        state["local_time"] = (
            t - segment["start"]
            if segment is not None else t
        )

        # Consumers should use motion, weight and local_time
        # to evaluate their personality-specific animations.
        # The scheduler rotation is intentionally excluded.

        state.pop("rotation", None)

        return state

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "reaction_strength": self.reaction_strength,
            "reaction_delay": self.reaction_delay,
            "reaction_duration": self.reaction_duration,
            "listener_reactions_enabled": self.enabled
        }

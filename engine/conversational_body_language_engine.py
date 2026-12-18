import math

from dialogue_context_engine import (
    DialogueContextEngine
)

from personality_body_language_engine import (
    PersonalityBodyLanguageEngine
)

from personality_movement_timing_engine import (
    PersonalityMovementTimingEngine
)


class ConversationalBodyLanguageEngine:

    SPEAKER_MOTIONS = {
        "greeting": "happy",
        "farewell": "happy",
        "question": "confused",
        "explanation": "talking",
        "direction": "talking",
        "agreement": "happy",
        "disagreement": "angry",
        "uncertainty": "confused",
        "excitement": "happy",
        "surprise": "surprised",
        "emphasis": "talking",
        "apology": "sad",
        "gratitude": "happy",
        "neutral": "talking",
        "listening": "listen_neutral"
    }

    LISTENER_MOTIONS = {
        "greeting": "listen_happy",
        "farewell": "listen_happy",
        "question": "listen_confused",
        "explanation": "listen_neutral",
        "direction": "listen_neutral",
        "agreement": "listen_happy",
        "disagreement": "listen_defensive",
        "uncertainty": "listen_confused",
        "excitement": "listen_happy",
        "surprise": "listen_surprised",
        "emphasis": "listen_neutral",
        "apology": "listen_sad",
        "gratitude": "listen_happy",
        "neutral": "listen_neutral",
        "listening": "listen_neutral"
    }

    def __init__(self, profile):

        self.profile = profile

        self.body_language = (
            PersonalityBodyLanguageEngine(
                profile
            )
        )

        self.timing = (
            PersonalityMovementTimingEngine(
                profile
            )
        )


    def evaluate(
        self,
        dialogue,
        t,
        role="speaker",
        base_duration=1.5,
        strength=1.0
    ):

        t = float(t)

        if not math.isfinite(t) or t < 0:

            raise ValueError(
                "Invalid conversation time"
            )

        config = self.body_language.evaluate(
            role,
            strength
        )

        classification = (
            DialogueContextEngine.classify(
                dialogue,
                role="speaker"
            )
        )

        context = classification["context"]

        schedule = self.timing.schedule(
            base_duration,
            role,
            strength
        )

        reaction_delay = (
            min(
                0.20 / config["motion_speed"],
                schedule["duration"] * 0.25
            )
            if role == "listener"
            else 0.0
        )

        local_time = max(
            0.0,
            t - reaction_delay
        )

        timing = self.timing.evaluate(
            local_time,
            base_duration,
            role,
            strength
        )

        envelope = timing["envelope"]

        if t < reaction_delay:

            envelope = 0.0

        if role == "speaker":

            motion = self.SPEAKER_MOTIONS[
                context
            ]

            gesture_context = context

        else:

            motion = self.LISTENER_MOTIONS[
                context
            ]

            gesture_context = "listening"

        return {

            "personality":
                self.profile.type,

            "role":
                role,

            "dialogue_context":
                context,

            "gesture_context":
                gesture_context,

            "motion":
                motion,

            "reaction_delay":
                reaction_delay,

            "local_time":
                local_time,

            "duration":
                schedule["duration"],

            "transition_duration":
                schedule["transition_duration"],

            "envelope":
                envelope,

            "gesture_strength":
                config["gesture_strength"]
                * envelope,

            "torso_strength":
                config["torso_strength"]
                * envelope,

            "weight_shift_strength":
                config["weight_shift_strength"]
                * envelope,

            "active":
                envelope > 0.0,

            "completed":
                t >= (
                    reaction_delay
                    + schedule["duration"]
                )
        }


    def statistics(self):

        return {
            "personality":
                self.profile.type,

            "supported_contexts":
                len(self.SPEAKER_MOTIONS),

            "speaker_motion_mappings":
                len(self.SPEAKER_MOTIONS),

            "listener_motion_mappings":
                len(self.LISTENER_MOTIONS),

            "supported_roles":
                2,

            "adaptive_reaction_delay":
                True,

            "external_api_required":
                False
        }

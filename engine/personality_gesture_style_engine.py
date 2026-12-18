import math

from personality_body_language_engine import (
    PersonalityBodyLanguageEngine
)

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)


class PersonalityGestureStyleEngine:

    SECONDARY_WEIGHTS = {
        "energetic": 0.65,
        "calm": 0.80,
        "confident": 0.55,
        "friendly": 0.75,
        "intelligent": 0.40,
        "strict": 0.30,
        "adventurous": 0.60
    }

    def __init__(self, profile):

        self.profile = profile

        self.body_language = (
            PersonalityBodyLanguageEngine(
                profile
            )
        )

        self.secondary_weight = (
            self.SECONDARY_WEIGHTS[
                profile.type
            ]
        )


    def evaluate(
        self,
        style="balanced",
        role="speaker",
        strength=1.0
    ):

        config = self.body_language.evaluate(
            role,
            strength
        )

        weights = dict(
            AsymmetricGestureEngine.get_weights(
                style
            )
        )

        if style == "right_dominant":

            weights["Left"] = (
                self.secondary_weight
            )

        elif style == "left_dominant":

            weights["Right"] = (
                self.secondary_weight
            )

        # Strength is applied separately.
        # Preserve the original balanced,
        # single-arm and subtle styles.

        gesture_strength = (
            config["gesture_strength"]
        )

        return {
            "personality":
                self.profile.type,

            "style":
                style,

            "role":
                role,

            "weights":
                weights,

            "gesture_strength":
                gesture_strength,

            "effective_weights": {
                side: weight * gesture_strength
                for side, weight in weights.items()
            },

            "transition_duration":
                config["transition_duration"],

            "motion_speed":
                config["motion_speed"]
        }


    def blend(
        self,
        outgoing_style,
        incoming_style,
        progress,
        role="speaker",
        strength=1.0
    ):

        progress = float(progress)

        if not math.isfinite(progress):

            raise ValueError(
                "Invalid transition progress"
            )

        p = max(0.0, min(1.0, progress))

        weight = (
            p ** 3
            * (p * (6 * p - 15) + 10)
        )

        outgoing = self.evaluate(
            outgoing_style,
            role,
            strength
        )

        incoming = self.evaluate(
            incoming_style,
            role,
            strength
        )

        return {

            side: (
                outgoing["effective_weights"][side]
                * (1.0 - weight)
                + incoming["effective_weights"][side]
                * weight
            )

            for side in ("Left", "Right")
        }


    def statistics(self):

        return {
            "personality":
                self.profile.type,

            "supported_personalities":
                len(self.SECONDARY_WEIGHTS),

            "supported_styles":
                len(AsymmetricGestureEngine.STYLES),

            "supported_roles":
                2,

            "secondary_arm_weight":
                self.secondary_weight,

            "smooth_transitions":
                True,

            "external_api_required":
                False
        }

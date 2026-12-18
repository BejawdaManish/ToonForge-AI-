import math

from dialogue_context_engine import (
    DialogueContextEngine
)


class ContextGestureMappingEngine:

    # gesture, fallback, style, strength, duration

    MAPPINGS = {
        "greeting": (
            "wave",
            "happy",
            "right_dominant",
            0.75,
            1.5
        ),

        "farewell": (
            "goodbye_wave",
            "happy",
            "right_dominant",
            0.60,
            1.8
        ),

        "question": (
            "open_palms",
            "confused",
            "balanced",
            0.65,
            1.4
        ),

        "explanation": (
            "explaining",
            "talking",
            "right_dominant",
            0.70,
            1.8
        ),

        "direction": (
            "pointing",
            "talking",
            "right_only",
            0.80,
            1.2
        ),

        "agreement": (
            "affirmative",
            "happy",
            "right_dominant",
            0.55,
            1.0
        ),

        "disagreement": (
            "defensive",
            "angry",
            "balanced",
            0.70,
            1.4
        ),

        "uncertainty": (
            "shrug",
            "confused",
            "balanced",
            0.60,
            1.5
        ),

        "excitement": (
            "celebration",
            "happy",
            "balanced",
            0.90,
            1.8
        ),

        "surprise": (
            "raised_hands",
            "surprised",
            "balanced",
            0.85,
            1.2
        ),

        "emphasis": (
            "emphatic",
            "talking",
            "right_dominant",
            0.85,
            1.3
        ),

        "apology": (
            "apologetic",
            "sad",
            "subtle",
            0.40,
            1.6
        ),

        "gratitude": (
            "appreciation",
            "happy",
            "balanced",
            0.50,
            1.4
        ),

        "listening": (
            "relaxed",
            "listen_neutral",
            "subtle",
            0.20,
            2.0
        ),

        "neutral": (
            "conversational",
            "talking",
            "balanced",
            0.45,
            1.5
        )
    }

    STYLES = (
        "balanced",
        "left_dominant",
        "right_dominant",
        "left_only",
        "right_only",
        "subtle"
    )

    @classmethod
    def resolve(
        cls,
        context,
        strength_multiplier=1.0,
        preferred_side="right",
        available_gestures=None
    ):

        if context not in cls.MAPPINGS:
            raise ValueError(
                "Unsupported dialogue context"
            )

        if preferred_side not in (
            "left", "right"
        ):
            raise ValueError(
                "Invalid preferred side"
            )

        if not math.isfinite(
            strength_multiplier
        ):
            raise ValueError(
                "Invalid strength multiplier"
            )

        (
            gesture,
            fallback,
            style,
            strength,
            duration
        ) = cls.MAPPINGS[context]

        if preferred_side == "left":

            style = {
                "right_dominant":
                    "left_dominant",
                "right_only":
                    "left_only",
                "left_dominant":
                    "right_dominant",
                "left_only":
                    "right_only"
            }.get(style, style)

        strength = max(
            0.0,
            min(
                1.0,
                strength * strength_multiplier
            )
        )

        # Until dedicated gestures are available,
        # use the existing animation fallback.

        available = (
            set()
            if available_gestures is None
            else set(available_gestures)
        )

        using_fallback = gesture not in available

        selected = (
            fallback
            if using_fallback
            else gesture
        )

        return {
            "context": context,
            "requested_gesture": gesture,
            "selected_gesture": selected,
            "fallback_gesture": fallback,
            "using_fallback": using_fallback,
            "style": style,
            "strength": strength,
            "preferred_duration": duration,
            "preferred_side": preferred_side
        }

    @classmethod
    def from_dialogue(
        cls,
        text,
        role="speaker",
        **settings
    ):

        classification = (
            DialogueContextEngine.classify(
                text,
                role=role
            )
        )

        mapping = cls.resolve(
            classification["context"],
            **settings
        )

        return {
            **mapping,
            "role": role,
            "matched_keywords":
                classification["matched_keywords"]
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_contexts":
                len(cls.MAPPINGS),

            "dedicated_gestures":
                len({
                    value[0]
                    for value in
                    cls.MAPPINGS.values()
                }),

            "fallback_gestures":
                len({
                    value[1]
                    for value in
                    cls.MAPPINGS.values()
                }),

            "supported_styles":
                len(cls.STYLES),

            "preferred_sides": 2,

            "fallback_supported": True
        }

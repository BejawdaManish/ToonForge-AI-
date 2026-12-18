import math

from dialogue_context_engine import DialogueContextEngine
from universal_head_motion_library import MOTIONS


class ListenerContextEngine:

    # reaction, head motion, facial emotion, strength

    REACTIONS = {
        "greeting": (
            "friendly_acknowledgment",
            "listen_happy", "happy", 0.65
        ),
        "question": (
            "thoughtful_tilt",
            "listen_confused", "confused", 0.55
        ),
        "explanation": (
            "understanding_nod",
            "listen_neutral", "neutral", 0.60
        ),
        "direction": (
            "attentive_response",
            "listen_neutral", "neutral", 0.50
        ),
        "agreement": (
            "affirmative_nod",
            "listen_happy", "happy", 0.65
        ),
        "disagreement": (
            "skeptical_response",
            "listen_confused", "confused", 0.65
        ),
        "uncertainty": (
            "curious_tilt",
            "listen_confused", "confused", 0.60
        ),
        "excitement": (
            "enthusiastic_response",
            "listen_happy", "happy", 0.85
        ),
        "surprise": (
            "surprised_response",
            "listen_surprised", "surprised", 0.85
        ),
        "emphasis": (
            "focused_attention",
            "listen_neutral", "neutral", 0.70
        ),
        "apology": (
            "empathetic_response",
            "listen_sad", "sad", 0.50
        ),
        "gratitude": (
            "appreciative_response",
            "listen_happy", "happy", 0.65
        ),
        "farewell": (
            "friendly_farewell",
            "listen_happy", "happy", 0.55
        ),
        "neutral": (
            "natural_listening",
            "listen_neutral", "neutral", 0.35
        )
    }

    EMOTION_FALLBACKS = {
        "happy": "excitement",
        "confused": "uncertainty",
        "surprised": "surprise",
        "sad": "apology"
    }

    EMOTIONS = {
        "neutral",
        "happy",
        "angry",
        "confused",
        "surprised",
        "sad",
        "talking"
    }

    @classmethod
    def evaluate(
        cls,
        dialogue,
        emotion="neutral",
        strength=1.0
    ):

        if emotion not in cls.EMOTIONS:
            raise ValueError("Unsupported emotion")

        if not math.isfinite(strength):
            raise ValueError("Invalid reaction strength")

        strength = max(0.0, min(1.0, strength))

        classification = DialogueContextEngine.classify(
            dialogue,
            role="speaker"
        )

        context = classification["context"]
        selected_context = context

        source = "dialogue"

        if context == "neutral":

            selected_context = cls.EMOTION_FALLBACKS.get(
                emotion,
                "neutral"
            )

            if selected_context != context:
                source = "emotion"

        reaction, motion, facial, intensity = (
            cls.REACTIONS[selected_context]
        )

        if context == "neutral" and emotion == "angry":

            reaction = "cautious_response"
            motion = "listen_defensive"
            facial = "neutral"
            intensity = 0.60
            source = "emotion"

        if motion not in MOTIONS:
            raise RuntimeError("Missing listener motion")

        return {
            "role": "listener",
            "speaker_context": context,
            "reaction_context": selected_context,
            "speaker_emotion": emotion,
            "reaction": reaction,
            "head_motion": motion,
            "facial_emotion": facial,
            "strength": intensity * strength,
            "source": source,
            "matched_keywords": classification[
                "matched_keywords"
            ]
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_contexts": len(cls.REACTIONS),
            "supported_emotions": len(cls.EMOTIONS),
            "supported_head_motions": len({
                value[1]
                for value in cls.REACTIONS.values()
            } | {"listen_defensive"}),
            "external_api_required": False
        }
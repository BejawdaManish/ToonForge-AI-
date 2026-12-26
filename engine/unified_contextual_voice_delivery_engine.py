import math

from unified_pitch_speed_engine import (
    UnifiedPitchSpeedEngine
)

from contextual_vocal_delivery_engine import (
    ContextualVocalDeliveryEngine
)

from conversational_emotional_transition_engine import (
    ConversationalEmotionalTransitionEngine
)

from intelligent_dialogue_emphasis_engine import (
    IntelligentDialogueEmphasisEngine
)


class UnifiedContextualVoiceDeliveryEngine:

    MIN_TEMPO = 0.94
    MAX_TEMPO = 1.04

    @classmethod
    def evaluate(
        cls,
        dialogue,
        index,
        strength=1.0,
        enabled=True
    ):

        if not 0 <= index < len(dialogue):
            raise ValueError("Invalid dialogue position")

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid contextual strength")

        strength = max(0.0, min(1.0, strength))

        line = dialogue[index]

        text = line.get("text", "")

        baseline = UnifiedPitchSpeedEngine.evaluate(
            text=text,
            emotion=line.get("emotion", "neutral"),
            personality=line.get(
                "voice_personality", "neutral"
            )
        )

        if not enabled or strength == 0.0:
            return baseline

        context = ContextualVocalDeliveryEngine.evaluate(
            text,
            strength=strength
        )

        transition = (
            ConversationalEmotionalTransitionEngine.evaluate(
                dialogue,
                index,
                strength=strength
            )
        )

        emphasis = IntelligentDialogueEmphasisEngine.evaluate(
            text,
            strength=strength
        )

        semitones = (
            baseline["semitones"]
            + context["semitones"]
            + transition["pitch_adjustment"]
            + emphasis["pitch_adjustment"]
        )

        semitones = round(
            max(
                UnifiedPitchSpeedEngine.MIN_SEMITONES,
                min(
                    UnifiedPitchSpeedEngine.MAX_SEMITONES,
                    semitones
                )
            ),
            6
        )

        tempo = (
            baseline["tempo_ratio"]
            * context["tempo_ratio"]
            * emphasis["tempo_ratio"]
        )

        tempo = round(
            max(
                cls.MIN_TEMPO,
                min(cls.MAX_TEMPO, tempo)
            ),
            6
        )

        pitch = 2.0 ** (semitones / 12.0)

        return {
            **baseline,
            "semitones": semitones,
            "pitch_ratio": pitch,
            "tempo_ratio": tempo,
            "active": (
                pitch != 1.0 or tempo != 1.0
            ),
            "contextual_enabled": True,
            "contextual_strength": strength,
            "intent": context["intent"],
            "emphasis": emphasis["emphasis"],
            "emphasis_words": emphasis["emphasis_words"],
            "previous_emotion": transition["previous_emotion"],
            "emotional_carry": transition["carry_weight"],
            "baseline_semitones": baseline["semitones"],
            "baseline_tempo": baseline["tempo_ratio"],
            "context_pitch_adjustment": context["semitones"],
            "transition_pitch_adjustment": (
                transition["pitch_adjustment"]
            ),
            "emphasis_pitch_adjustment": (
                emphasis["pitch_adjustment"]
            )
        }

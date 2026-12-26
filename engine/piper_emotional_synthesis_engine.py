from unified_voice_delivery_engine import (
    UnifiedVoiceDeliveryEngine
)


class PiperEmotionalSynthesisEngine:

    @classmethod
    def build_config(
        cls,
        voice,
        emotion="neutral",
        intensity=1.0,
        enabled=True,
        personality="neutral",
        personality_strength=1.0,
        personality_enabled=False
    ):

        from piper_tts import SynthesisConfig

        profile = UnifiedVoiceDeliveryEngine.evaluate(
            emotion=emotion,
            personality=personality,
            emotional_intensity=intensity,
            personality_strength=personality_strength,
            emotional_enabled=enabled,
            personality_enabled=personality_enabled
        )

        if not profile["active"]:
            return None

        defaults = voice.config

        return SynthesisConfig(
            length_scale=(
                defaults.length_scale
                * profile["length_multiplier"]
            ),
            noise_scale=(
                defaults.noise_scale
                * profile["noise_multiplier"]
            ),
            noise_w_scale=(
                defaults.noise_w_scale
                * profile["noise_width_multiplier"]
            ),
            sentence_silence=profile["sentence_silence"],
            normalize_audio=True,
            volume=1.0
        )

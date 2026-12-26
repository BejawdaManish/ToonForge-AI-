import math

from audio_enhancement_engine import dialogue_pause

from intelligent_dialogue_pause_engine import (
    IntelligentDialoguePauseEngine
)

from punctuation_speech_rhythm_engine import (
    PunctuationSpeechRhythmEngine
)

from personality_dialogue_pause_engine import (
    PersonalityDialoguePauseEngine
)


class ConversationalPauseEngine:

    MIN_PAUSE = 0.12
    MAX_PAUSE = 0.90

    @classmethod
    def evaluate(
        cls,
        dialogue,
        index,
        strength=1.0,
        enabled=True
    ):

        total = len(dialogue)

        if not 0 <= index < total:
            raise ValueError("Invalid dialogue position")

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid conversational strength")

        strength = max(0.0, min(1.0, strength))

        line = dialogue[index]

        baseline = dialogue_pause(
            line,
            index,
            total
        )

        if not enabled or strength == 0.0:
            return baseline

        # Preserve existing ending and punchline timing.
        if index >= total - 2:
            return baseline

        intelligent = IntelligentDialoguePauseEngine.evaluate(
            line,
            index,
            total,
            strength=strength
        )

        punctuation = PunctuationSpeechRhythmEngine.evaluate(
            line.get("text", ""),
            strength=strength
        )

        personality = PersonalityDialoguePauseEngine.evaluate(
            line.get("voice_personality", "neutral"),
            strength=strength
        )

        next_line = dialogue[index + 1]

        same_speaker = (
            line["speaker"] == next_line["speaker"]
        )

        if same_speaker:
            transition = -0.08

        else:
            transition = 0.04

            if punctuation["category"] == "question":
                transition += 0.04

        pause = (
            intelligent
            + punctuation["pause_adjustment"]
            + personality["pause_adjustment"]
            + transition * strength
        )

        return round(
            max(
                cls.MIN_PAUSE,
                min(cls.MAX_PAUSE, pause)
            ),
            6
        )

import math

from emotional_pitch_profile_engine import (
    EmotionalPitchProfileEngine
)


class ConversationalEmotionalTransitionEngine:

    MAX_CARRY = 0.20
    TURN_DECAY = 0.75
    MAX_HISTORY_DISTANCE = 4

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
            raise ValueError("Invalid transition strength")

        strength = max(0.0, min(1.0, strength))

        line = dialogue[index]

        speaker = line["speaker"]

        current = EmotionalPitchProfileEngine.evaluate(
            line.get("emotion", "neutral")
        )

        previous = None
        distance = 0

        if enabled and strength > 0.0:

            for position in range(
                index - 1,
                max(-1, index - cls.MAX_HISTORY_DISTANCE - 1),
                -1
            ):

                candidate = dialogue[position]

                if candidate["speaker"] == speaker:

                    previous = EmotionalPitchProfileEngine.evaluate(
                        candidate.get("emotion", "neutral")
                    )

                    distance = index - position

                    break

        carry = 0.0
        adjustment = 0.0

        if (
            previous is not None
            and previous["emotion"] != current["emotion"]
        ):

            carry = (
                cls.MAX_CARRY
                * strength
                * cls.TURN_DECAY ** (distance - 1)
            )

            adjustment = (
                previous["semitones"]
                - current["semitones"]
            ) * carry

        adjustment = round(adjustment, 6)

        return {
            "speaker": speaker,
            "emotion": current["emotion"],
            "previous_emotion": (
                previous["emotion"]
                if previous is not None else None
            ),
            "history_distance": distance,
            "carry_weight": round(carry, 6),
            "pitch_adjustment": adjustment,
            "enabled": bool(enabled),
            "active": adjustment != 0.0
        }

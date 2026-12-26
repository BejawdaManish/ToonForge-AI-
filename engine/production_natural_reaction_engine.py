import math
import os

from listener_context_engine import ListenerContextEngine

from unified_natural_reaction_engine import (
    UnifiedNaturalReactionEngine
)

from universal_head_motion_library import (
    LISTENER_REACTIONS
)


class ProductionNaturalReactionEngine:

    def __init__(
        self,
        profile,
        speaker,
        story,
        timeline,
        emotional_enabled=False
    ):

        self.profile = profile
        self.speaker = speaker
        self.emotional_enabled = emotional_enabled

        self.enabled = profile.enabled(
            "listener_reactions"
        )

        self.segments = []

        if len(story["dialogue"]) != len(timeline):
            raise ValueError("Story and timeline mismatch")

        for line, timing in zip(
            story["dialogue"],
            timeline
        ):

            if line["speaker"] != timing["speaker"]:
                raise ValueError("Speaker mismatch")

            start = float(timing["start"])
            end = float(timing["end"])

            if not (
                math.isfinite(start)
                and math.isfinite(end)
                and 0 <= start < end
            ):
                raise ValueError("Invalid dialogue interval")

            emotion = str(
                line.get("emotion", "neutral")
            ).lower()

            motion = LISTENER_REACTIONS.get(
                emotion, "listen_neutral"
            )

            reaction_strength = self.profile.reaction_intensity

            if os.getenv(
                "TOONFORGE_COORDINATED_LISTENER_REACTIONS", "0"
            ) == "1":

                dialogue = line.get(
                    "text", line.get("dialogue", "")
                )

                if isinstance(dialogue, str) and dialogue.strip():

                    context = ListenerContextEngine.evaluate(
                        dialogue,
                        emotion=(
                            emotion
                            if emotion in ListenerContextEngine.EMOTIONS
                            else "neutral"
                        )
                    )

                    motion = context["head_motion"]

                    reaction_strength *= (
                        0.75 + 0.25 * context["strength"]
                    )

            self.segments.append({
                "reaction_strength": reaction_strength,
                "speaker": line["speaker"],
                "start": start,
                "end": end,
                "emotion": emotion,
                "motion": motion
            })

        self.segments.sort(
            key=lambda item: item["start"]
        )

    def evaluate(self, t):

        if not math.isfinite(t) or t < 0:
            raise ValueError("Invalid animation time")

        zero = (0.0, 0.0, 0.0)

        inactive = {
            "active": False,
            "head_rotation": zero,
            "torso_rotation": zero,
            "shoulder_rotations": {
                "Left": zero,
                "Right": zero
            }
        }

        if not self.enabled:
            return inactive

        active = [
            segment
            for segment in self.segments
            if segment["start"] <= t < segment["end"]
        ]

        if not active:
            return inactive

        if any(
            segment["speaker"] == self.speaker
            for segment in active
        ):
            return inactive

        segment = active[0]

        return UnifiedNaturalReactionEngine.evaluate(
            personality=self.profile.type,
            motion=segment["motion"],
            elapsed=t - segment["start"],
            dialogue_duration=(
                segment["end"] - segment["start"]
            ),
            role="listener",
            emotion=(
                segment["emotion"]
                if self.emotional_enabled
                else "neutral"
            ),
            strength=segment["reaction_strength"]
        )

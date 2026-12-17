import math

from universal_head_motion_library import (
    evaluate_motion,
    smooth,
    LISTENER_REACTIONS
)


class HeadMotionScheduler:

    def __init__(
        self,
        character_id,
        story,
        timeline,
        reaction_delay=0.20,
        reaction_duration=1.20,
        transition_duration=0.25,
        reaction_strength=0.75
    ):

        self.character_id = character_id

        self.transition_duration = transition_duration
        self.reaction_strength = reaction_strength

        self.segments = []

        values = (
            reaction_delay,
            reaction_duration,
            transition_duration,
            reaction_strength
        )

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Invalid scheduler settings")

        if reaction_delay < 0:
            raise ValueError("Invalid reaction delay")

        if reaction_duration <= 0:
            raise ValueError("Invalid reaction duration")

        if transition_duration <= 0:
            raise ValueError("Invalid transition duration")

        if not 0 <= reaction_strength <= 1:
            raise ValueError("Invalid reaction strength")

        dialogue = story["dialogue"]

        if len(dialogue) != len(timeline):
            raise ValueError("Story and timeline mismatch")

        allowed = {
            "neutral",
            "talking",
            "angry",
            "confused",
            "happy",
            "surprised",
            "sad"
        }

        for line, timing in zip(dialogue, timeline):

            if line["speaker"] != timing["speaker"]:
                raise ValueError("Speaker mismatch")

            start = float(timing["start"])
            end = float(timing["end"])

            if not all(
                math.isfinite(v)
                for v in (start, end)
            ):
                raise ValueError("Invalid timing")

            if start < 0 or end <= start:
                raise ValueError("Invalid dialogue interval")

            emotion = str(
                line.get("emotion", "neutral")
            ).lower()

            if line["speaker"] == character_id:

                role = "speaker"

                motion = (
                    emotion
                    if emotion in allowed
                    else "talking"
                )

            else:

                role = "listener"

                motion = LISTENER_REACTIONS.get(
                    emotion,
                    "listen_neutral"
                )

                start += reaction_delay

                end = min(
                    end,
                    start + reaction_duration
                )

            if end > start:

                self.segments.append({
                    "start": start,
                    "end": end,
                    "role": role,
                    "motion": motion
                })

        self.segments.sort(
            key=lambda item: item["start"]
        )

    def select(self, t):

        if not math.isfinite(t) or t < 0:
            raise ValueError("Invalid animation time")

        active = [
            segment
            for segment in self.segments
            if segment["start"] <= t < segment["end"]
        ]

        if not active:
            return None

        return next(
            (
                segment
                for segment in active
                if segment["role"] == "speaker"
            ),
            active[0]
        )

    def evaluate(self, t):

        segment = self.select(t)

        base = evaluate_motion("idle", t)

        if segment is None:

            return {
                "role": "idle",
                "motion": "idle",
                "weight": 0.0,
                "rotation": base
            }

        local_time = t - segment["start"]

        remaining = segment["end"] - t

        weight = min(
            smooth(
                local_time / self.transition_duration
            ),
            smooth(
                remaining / self.transition_duration
            )
        )

        if segment["role"] == "listener":

            weight *= self.reaction_strength

        target = evaluate_motion(
            segment["motion"],
            local_time
        )

        rotation = tuple(
            a * (1.0 - weight) + b * weight
            for a, b in zip(base, target)
        )

        return {
            "role": segment["role"],
            "motion": segment["motion"],
            "weight": weight,
            "rotation": rotation
        }

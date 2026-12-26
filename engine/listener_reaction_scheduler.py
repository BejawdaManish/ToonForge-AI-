import math
import hashlib

from emotion_reaction_profile_engine import EmotionReactionProfile

from personality_listener_engine import (
    PersonalityListenerEngine
)


class ListenerReactionScheduler:

    def __init__(
        self,
        profile,
        actor_id=None,
        emotion_reactions=False
    ):

        if type(emotion_reactions) is not bool:
            raise ValueError("Invalid emotional reaction flag")

        self.emotion_reactions = emotion_reactions

        self.profile = profile

        self.actor_id = (
            profile.character_id
            if actor_id is None
            else str(actor_id)
        )

        self.engine = PersonalityListenerEngine(
            profile
        )

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    def variation(self, event_id):

        key = (
            f"{self.actor_id}:{event_id}"
        ).encode("utf-8")

        digest = hashlib.sha256(key).digest()

        number = int.from_bytes(
            digest[:8], "big"
        )

        return number / (2**64 - 1)

    def schedule(
        self,
        dialogue,
        start,
        end,
        emotion="neutral",
        event_id=0
    ):

        if not all(
            math.isfinite(v)
            for v in (start, end)
        ):
            raise ValueError("Invalid event timing")

        if start < 0 or end <= start:
            raise ValueError("Invalid event interval")

        reaction = self.engine.evaluate(
            dialogue,
            emotion
        )

        speed = reaction["motion_speed"]

        variation = self.variation(event_id)

        delay = (
            0.15 + variation * 0.30
        ) / speed

        duration = (
            0.85 + variation * 0.50
        ) / speed

        reaction_emotion = reaction.get(
            "facial_emotion",
            emotion
        )

        if reaction_emotion in ("neutral", "talking"):
            reaction_emotion = emotion

        emotional_profile = EmotionReactionProfile.evaluate(
            reaction_emotion
            if self.emotion_reactions
            else "neutral"
        )

        if self.emotion_reactions:

            delay *= emotional_profile[
                "reaction_delay_multiplier"
            ]

            duration *= emotional_profile[
                "reaction_duration_multiplier"
            ]

            reaction = dict(reaction)

            for key, channel in (
                ("head_strength", "head_reaction_multiplier"),
                ("facial_strength", "facial_reaction_multiplier"),
                ("gesture_strength", "body_reaction_multiplier")
            ):

                reaction[key] = max(
                    0.0,
                    min(
                        1.0,
                        reaction[key] * emotional_profile[channel]
                    )
                )

        reaction_start = start + delay

        reaction_end = min(
            reaction_start + duration,
            end
        )

        active = (
            reaction["enabled"]
            and reaction["reaction_strength"] > 0
            and reaction_end - reaction_start >= 0.10
        )

        return {
            **reaction,

            "actor_id": self.actor_id,

            "event_id": event_id,

            "dialogue_start": start,

            "dialogue_end": end,

            "reaction_start": reaction_start,

            "reaction_end": reaction_end,

            "delay": delay,

            "duration": max(
                0.0,
                reaction_end - reaction_start
            ),

            "scheduled": active,
            **({
                "emotion_reactions": True,
                "emotion_reaction_profile": emotional_profile
            } if self.emotion_reactions else {})
        }

    def evaluate(
        self,
        event,
        time,
        role="listener"
    ):

        if not math.isfinite(time):
            raise ValueError("Invalid evaluation time")

        if role not in (
            "speaker", "listener", "idle"
        ):
            raise ValueError("Invalid role")

        if event["actor_id"] != self.actor_id:
            raise ValueError("Actor ownership mismatch")

        start = event["reaction_start"]

        end = event["reaction_end"]

        active = (
            event["scheduled"]
            and role == "listener"
            and start <= time < end
        )

        weight = 0.0
        local_time = 0.0

        if active:

            duration = event["duration"]

            local_time = time - start

            progress = local_time / duration

            attack = self.smoothstep(
                progress / 0.25
            )

            release = self.smoothstep(
                (1.0 - progress) / 0.30
            )

            weight = attack * release

        return {
            **event,

            "role": role,

            "active": active,

            "local_time": local_time,

            "weight": weight,

            "effective_head_strength":
                event["head_strength"] * weight,

            "effective_facial_strength":
                event["facial_strength"] * weight,

            "effective_gesture_strength":
                event["gesture_strength"] * weight
        }
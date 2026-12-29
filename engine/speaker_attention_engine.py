import math
import os

from speaker_transition_engine import SpeakerTransitionEngine


class SpeakerAttentionEngine:

    def __init__(self, speaker_engine, transition_duration=0.35):

        self.engine = speaker_engine

        self.transition = SpeakerTransitionEngine(
            speaker_engine,
            transition_duration
        )

        self.duration = transition_duration

        self.targets = (None, *speaker_engine.actor_ids)

        self.segments = []

        weights = self.one_hot(None)

        for event in self.transition.transitions:

            t = event["time"]

            if self.segments:
                weights = self.evaluate_weights(t)

            self.segments.append({
                "start": t,
                "source": dict(weights),
                "destination": self.one_hot(
                    event["current_speaker"]
                )
            })

    def one_hot(self, target):

        return {
            actor: float(actor == target)
            for actor in self.targets
        }

    def evaluate_weights(self, time):

        if not math.isfinite(time) or time < 0:
            raise ValueError("Invalid animation time")

        segment = next(
            (
                item
                for item in reversed(self.segments)
                if item["start"] <= time
            ),
            None
        )

        if segment is None:
            return self.one_hot(None)

        progress = min(
            1.0,
            (time - segment["start"]) / self.duration
        )

        weight = progress**2 * (3 - 2 * progress)

        return {
            actor: (
                segment["source"][actor] * (1 - weight)
                + segment["destination"][actor] * weight
            )
            for actor in self.targets
        }

    def evaluate(self, actor_id, time):

        state = self.engine.evaluate_actor(actor_id, time)

        weights = self.evaluate_weights(time)

        # Prevent characters from targeting themselves.
        self_weight = weights[actor_id]
        weights[actor_id] = 0.0

        if (
            os.getenv(
                "TOONFORGE_MUTUAL_CONVERSATIONAL_ATTENTION",
                "0"
            ) == "1"
        ):
            others = [
                other_id
                for other_id in self.engine.actor_ids
                if other_id != actor_id
            ]

            if others:

                share = self_weight / len(others)

                for other_id in others:
                    weights[other_id] += share

            else:

                weights[None] += self_weight
        else:
            weights[None] += self_weight

        target = max(
            self.targets,
            key=lambda item: weights[item]
        )

        return {
            **state,

            "attention_weights": weights,

            "dominant_target": target,

            "attention_strength": 1.0 - weights[None],

            "neutral_weight": weights[None]
        }

    def statistics(self):

        return {
            "actors": len(self.engine.actor_ids),

            "attention_segments": len(self.segments),

            "transition_duration": self.duration,

            "interruption_safe_weights": True
        }
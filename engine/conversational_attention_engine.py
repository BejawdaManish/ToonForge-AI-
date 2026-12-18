from active_speaker_engine import ActiveSpeakerEngine
from speaker_attention_engine import SpeakerAttentionEngine
from gaze_target_engine import GazeTargetEngine


class ConversationalAttentionEngine:

    def __init__(self, actors, timeline, transition_duration=0.35):

        actors = list(actors)
        timeline = list(timeline)

        self.actor_ids = [
            actor["actor_id"] for actor in actors
        ]

        self.speaker = ActiveSpeakerEngine(
            self.actor_ids, timeline
        )

        self.attention = SpeakerAttentionEngine(
            self.speaker,
            transition_duration
        )

        self.geometry = GazeTargetEngine(
            actors, timeline
        )

    def evaluate(self, actor_id, time):

        state = self.attention.evaluate(
            actor_id, time
        )

        weights = state["attention_weights"]

        origin = self.geometry.eye_center(actor_id)

        forward = self.geometry.forward_target(actor_id)

        direction = (forward - origin).normalized()

        blended = direction * weights[None]

        for target_id in self.actor_ids:

            if target_id == actor_id:
                continue

            weight = weights[target_id]

            if weight <= 0:
                continue

            position = self.geometry.eye_center(
                target_id
            )

            offset = position - origin

            if offset.length <= 1e-8:
                blended += direction * weight
                continue

            blended += offset.normalized() * weight

        fallback = blended.length <= 1e-8

        if fallback:
            blended = direction.copy()

        target = origin + blended.normalized() * 5.0

        return {
            **state,

            "origin": origin,

            "target": target,

            "target_id": state["dominant_target"],

            "direction": blended.normalized(),

            "fallback": fallback
        }

    def statistics(self):

        return {
            **self.attention.statistics(),

            "world_space_attention": True,

            "self_target_prevention": True,

            "directional_blending": True
        }
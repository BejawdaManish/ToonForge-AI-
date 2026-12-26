from active_speaker_engine import ActiveSpeakerEngine

from listener_context_engine import ListenerContextEngine

from emotion_movement_profile_engine import EmotionMovementProfile


class ActorEmotionResolver:

    def __init__(self, actor_ids, timeline):

        self.speaker = ActiveSpeakerEngine(
            actor_ids,
            timeline
        )

    def evaluate(self, actor_id, time):

        state = self.speaker.evaluate_actor(
            actor_id,
            time
        )

        role = state["role"]

        source_emotion = EmotionMovementProfile.resolve_emotion(
            state["emotion"]
        )

        if role == "speaker":

            emotion = source_emotion
            strength = 1.0
            source = "own_dialogue"

        elif role == "listener":

            reaction = ListenerContextEngine.evaluate(
                state["dialogue"],
                emotion=source_emotion,
                strength=1.0
            )

            emotion = reaction["facial_emotion"]
            strength = reaction["strength"]
            source = "listener_reaction"

        else:

            emotion = "neutral"
            strength = 0.0
            source = "idle"

        movement = EmotionMovementProfile.evaluate(
            emotion,
            strength
        )

        return {
            **movement,

            "actor_id": actor_id,
            "role": role,
            "time": float(time),
            "source": source,
            "source_emotion": source_emotion,
            "line_index": state["line_index"],
            "overlapping_dialogue":
                state["overlapping_dialogue"]
        }

    def statistics(self):

        return {
            **self.speaker.statistics(),
            "actor_specific_emotion": True,
            "listener_reaction_support": True,
            "simultaneous_speaker_support": True,
            "blender_independent": True
        }

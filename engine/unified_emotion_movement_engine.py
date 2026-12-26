import math

from emotion_posture_profile_engine import EmotionPostureProfile

from emotion_gesture_profile_engine import EmotionGestureProfile

from actor_emotion_resolver import ActorEmotionResolver

from personality_emotion_movement_engine import (
    PersonalityEmotionMovementEngine
)

from emotion_movement_transition_engine import (
    EmotionMovementTransitionEngine
)


class UnifiedEmotionMovementEngine:

    def __init__(
        self,
        actors,
        timeline,
        transition_duration=0.4
    ):

        actors = list(actors)

        if not actors:
            raise ValueError("Missing actors")

        actor_ids = [
            actor["actor_id"]
            for actor in actors
        ]

        if len(set(actor_ids)) != len(actor_ids):
            raise ValueError("Duplicate actors")

        self.resolver = ActorEmotionResolver(
            actor_ids,
            timeline
        )

        self.profiles = {}
        self.transitions = {}
        self.last_times = {}

        for actor in actors:

            aid = actor["actor_id"]

            self.profiles[aid] = (
                PersonalityEmotionMovementEngine(
                    actor["character_id"]
                )
            )

            self.transitions[aid] = (
                EmotionMovementTransitionEngine(
                    transition_duration
                )
            )

            self.last_times[aid] = None

    def evaluate(
        self,
        actor_id,
        time,
        base_speed=0.75
    ):

        if actor_id not in self.profiles:
            raise ValueError("Unknown actor")

        if isinstance(time, bool):
            raise ValueError("Invalid time")

        time = float(time)

        if not math.isfinite(time) or time < 0.0:
            raise ValueError("Invalid time")

        previous_time = self.last_times[actor_id]

        if (
            previous_time is not None
            and time < previous_time
        ):
            raise ValueError(
                "Non-monotonic actor timeline"
            )

        profile = self.profiles[actor_id]

        baseline = profile.evaluate(
            "neutral",
            0.0,
            base_speed
        )

        state = self.resolver.evaluate(
            actor_id,
            time
        )

        transition = self.transitions[actor_id]

        dt = (
            0.0
            if previous_time is None
            else time - previous_time
        )

        transition.evaluate(dt)

        transition.set_target(
            state["emotion"],
            state["strength"]
        )

        smooth = transition.evaluate(0.0)

        self.last_times[actor_id] = time

        walking = profile.clamp(
            baseline["personality_walking_speed"]
            * smooth["walking_multiplier"],
            0.5,
            1.5
        )

        turning = profile.clamp(
            baseline["personality_turning_bias"]
            + smooth["turning_bias"],
            -0.25,
            0.25
        )

        return {
            **baseline,

            "actor_id": actor_id,
            "time": time,
            "role": state["role"],
            "emotion": state["emotion"],
            "emotion_strength": state["strength"],
            "emotion_source": state["source"],

            "walking_speed_factor": walking,

            "emotion_walking_multiplier":
                smooth["walking_multiplier"],

            "emotion_arm_swing_multiplier":
                smooth["arm_swing_multiplier"],

            "emotion_torso_motion_multiplier":
                smooth["torso_motion_multiplier"],

            "emotion_turning_bias":
                smooth["turning_bias"],

            "emotion_head_motion_multiplier":
                smooth["head_motion_multiplier"],

            "emotion_gesture_profile": {
                channel: smooth[channel]
                for channel in EmotionGestureProfile.CHANNELS
            },

            "emotion_posture_profile": {
                channel: smooth[channel]
                for channel in EmotionPostureProfile.CHANNELS
            },

            "turning_bias": turning,

            "transition_progress":
                smooth["progress"],

            "transition_completed":
                smooth["completed"]
        }

    def reset(self):

        for aid, transition in self.transitions.items():

            transition.reset()

            self.last_times[aid] = None

    def statistics(self):

        return {
            "actors": len(self.profiles),
            "actor_isolation": True,
            "smooth_emotion_transitions": True,
            "personality_emotion_blending": True,
            "neutral_compatibility": True,
            "blender_independent": True
        }

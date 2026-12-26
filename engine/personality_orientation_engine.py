import math
import os

from world_space_orientation_engine import (
    WorldSpaceOrientationEngine
)

from orientation_transition_engine import (
    OrientationTransitionEngine
)


class PersonalityOrientationEngine:

    PROFILES = {
        "energetic": (0.95, 1.0, 1.2),
        "confident": (0.8, 0.9, 0.9),
        "friendly": (0.85, 0.95, 1.0),
        "intelligent": (0.75, 0.9, 0.85),
        "calm": (0.65, 0.8, 0.7),
        "strict": (0.85, 0.95, 0.95),
        "adventurous": (0.9, 1.0, 1.1)
    }

    ROLE_WEIGHTS = {
        "speaker": 0.65,
        "listener": 1.0,
        "idle": 0.0
    }

    EMOTION_WEIGHTS = {
        "neutral": 1.0,
        "talking": 1.0,
        "happy": 1.0,
        "angry": 1.1,
        "confused": 0.85,
        "surprised": 1.1,
        "sad": 0.7
    }

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        if profile.type not in self.PROFILES:
            raise ValueError("Unknown personality")

        (
            self.head_strength,
            self.torso_strength,
            self.speed
        ) = self.PROFILES[profile.type]

        self.orientation = WorldSpaceOrientationEngine(rig)

        self.transition = OrientationTransitionEngine()

    def evaluate(
        self,
        direction,
        dt,
        role="listener",
        emotion="neutral",
        attention_strength=1.0
    ):

        if role not in self.ROLE_WEIGHTS:
            raise ValueError("Invalid role")

        if not math.isfinite(attention_strength):
            raise ValueError("Invalid attention strength")

        attention_strength = max(
            0.0,
            min(1.0, attention_strength)
        )

        role_weight = self.ROLE_WEIGHTS[role]

        if (
            os.getenv(
                "TOONFORGE_SPEAKER_BODY_ORIENTATION",
                "0"
            ) == "1"
            and role == "speaker"
        ):
            role_weight = 0.85

        strength = min(
            1.0,
            role_weight
            * self.EMOTION_WEIGHTS.get(emotion, 1.0)
            * attention_strength
        )

        target = self.orientation.evaluate_direction(
            direction,
            strength
        )

        head_weight = (
            self.head_strength
            * self.profile.head_motion_intensity
        )

        if not self.profile.enabled("head_motion"):
            head_weight = 0.0

        torso_weight = self.torso_strength

        if role == "listener":

            if not self.profile.enabled("listener_reactions"):

                head_weight = 0.0
                torso_weight = 0.0

        target["head_yaw"] *= head_weight
        target["head_pitch"] *= head_weight

        target["torso_yaw"] *= torso_weight
        target["torso_pitch"] *= torso_weight

        result = self.transition.update(
            target,
            dt,
            motion_speed=self.speed
        )

        return {
            **result,
            "personality": self.profile.type,
            "role": role,
            "emotion": emotion,
            "strength": strength,
            "head_weight": head_weight,
            "torso_weight": torso_weight,
            "motion_speed": self.speed
        }

    def reset(self):

        self.transition.reset()

        self.orientation.solver.reset()

    def statistics(self):

        return {
            "personality": self.profile.type,
            "head_strength": self.head_strength,
            "torso_strength": self.torso_strength,
            "motion_speed": self.speed,
            "personality_orientation": True,
            "role_aware_orientation": True,
            "emotion_aware_orientation": True,
            "smooth_transitions": True,
            "rear_yaw_stabilization": True
        }
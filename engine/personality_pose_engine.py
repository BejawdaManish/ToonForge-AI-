import math

from natural_pose_engine import NaturalPoseEngine

RESTING_STRENGTHS = {
    "energetic": 0.35,
    "confident": 0.65,
    "friendly": 0.50,
    "intelligent": 0.55,
    "calm": 0.60,
    "strict": 0.70,
    "adventurous": 0.40
}


class PersonalityPoseEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.engine = NaturalPoseEngine(rig)

        if profile.type not in RESTING_STRENGTHS:
            raise ValueError(
                f"Unsupported personality: {profile.type}"
            )

        self.resting_strength = RESTING_STRENGTHS[
            profile.type
        ]

    def get_strength(self, multiplier=1.0):

        if not math.isfinite(multiplier):
            raise ValueError("Invalid pose multiplier")

        return max(
            0.0,
            min(
                1.0,
                self.resting_strength * multiplier
            )
        )

    def get_pose(self, multiplier=1.0):

        return self.engine.get_rest_pose(
            self.get_strength(multiplier)
        )

    def apply(self, multiplier=1.0):

        return self.engine.apply(
            self.get_strength(multiplier)
        )

    def reset(self):

        self.engine.reset()

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "resting_strength": self.resting_strength,
            "controllers": len(self.engine.controls)
        }

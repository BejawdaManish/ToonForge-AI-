import math


STANDING_PROFILES = {
    "friendly":     (0.80, 0.35),
    "energetic":    (0.65, 0.60),
    "confident":    (0.55, 0.25),
    "intelligent":  (0.85, 0.20),
    "calm":         (1.00, 0.15),
    "strict":       (0.45, 0.05),
    "adventurous":  (0.75, 0.70)
}


CHARACTER_PERSONALITIES = {
    "athlete_01": "energetic",
    "businessman_01": "confident",
    "college_student_01": "friendly",
    "developer_01": "intelligent",
    "doctor_01": "calm",
    "gamer_01": "energetic",
    "scientist_01": "intelligent",
    "student_01": "friendly",
    "tall_student_01": "friendly",
    "teacher_01": "strict",
    "traveller_01": "adventurous"
}


def resolve_standing_profile(character):

    if character not in CHARACTER_PERSONALITIES:
        raise ValueError(
            f"Unknown character: {character}"
        )

    personality = CHARACTER_PERSONALITIES[character]

    strength, asymmetry = STANDING_PROFILES[personality]

    return {
        "character": character,
        "personality": personality,
        "strength": strength,
        "asymmetry": asymmetry
    }


class PersonalityStandingEngine:

    def __init__(self, rig, character):

        from natural_pose_engine import NaturalPoseEngine

        self.engine = NaturalPoseEngine(rig)
        self.profile = resolve_standing_profile(character)

    def evaluate(self, intensity=1.0, direction=1.0):

        if not all(
            math.isfinite(v)
            for v in (intensity, direction)
        ):
            raise ValueError("Invalid standing parameters")

        intensity = max(0.0, min(1.0, intensity))
        direction = max(-1.0, min(1.0, direction))

        return {
            **self.profile,
            "strength": self.profile["strength"] * intensity,
            "asymmetry": self.profile["asymmetry"] * direction
        }

    def apply(self, intensity=1.0, direction=1.0):

        config = self.evaluate(intensity, direction)

        pose = self.engine.apply_standing(
            strength=config["strength"],
            asymmetry=config["asymmetry"]
        )

        return {
            **config,
            "pose": pose
        }

    def statistics(self):

        return {
            **self.profile,
            "controllers": len(self.engine.controls)
        }

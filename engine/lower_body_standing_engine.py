import math


LOWER_BODY_PROFILES = {
    "friendly":     (5.0, 0.35),
    "energetic":    (8.0, 0.60),
    "confident":    (3.0, 0.25),
    "intelligent":  (4.0, 0.20),
    "calm":         (5.0, 0.15),
    "strict":       (2.0, 0.05),
    "adventurous":  (7.0, 0.70)
}


class LowerBodyStandingEngine:

    def __init__(self, leg_rig, personality):

        if personality not in LOWER_BODY_PROFILES:
            raise ValueError(
                f"Unknown personality: {personality}"
            )

        self.leg_rig = leg_rig
        self.personality = personality

    def evaluate(self, strength=1.0, direction=1.0):

        if not all(
            math.isfinite(v)
            for v in (strength, direction)
        ):
            raise ValueError("Invalid standing parameters")

        strength = max(0.0, min(1.0, strength))
        direction = max(-1.0, min(1.0, direction))

        flexion, asymmetry = LOWER_BODY_PROFILES[
            self.personality
        ]

        poses = {}

        for side in ("Left", "Right"):

            sign = -1 if side == "Left" else 1

            variation = (
                sign * asymmetry * direction
            )

            knee = (
                flexion *
                (1.0 + variation * 0.30) *
                strength
            )

            hip = -knee * 0.50
            ankle = -(hip + knee)

            poses[side] = {
                "hip": hip,
                "knee": knee,
                "ankle": ankle
            }

        return {
            "personality": self.personality,
            "strength": strength,
            "direction": direction,
            "legs": poses
        }

    def apply(self, strength=1.0, direction=1.0):

        result = self.evaluate(
            strength,
            direction
        )

        for side, pose in result["legs"].items():

            self.leg_rig.apply_pose(
                side,
                **pose
            )

        return result

    def keyframe(self, frame):

        self.leg_rig.keyframe(frame)

    def reset(self):

        self.leg_rig.reset()

    def statistics(self):

        return {
            "personality": self.personality,
            "controllers": 7,
            "knee_flexion": True,
            "hip_compensation": True,
            "ankle_compensation": True,
            "ground_locking": False
        }

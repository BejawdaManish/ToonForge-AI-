import math

from universal_head_motion_engine import (
    apply_head_rotation
)

from universal_head_motion_library import (
    evaluate_motion,
    blend_motion,
    MOTIONS,
    LISTENER_REACTIONS
)


class EmotionHeadMotion:

    def __init__(self, rig, intensity=1.0):

        self.rig = rig
        self.head = rig["head"]

        if not math.isfinite(intensity):
            raise ValueError("Invalid intensity")

        self.intensity = max(
            0.0, min(2.0, intensity)
        )

    def reset(self):

        self.head.rotation_euler = (0, 0, 0)

    def apply(self, motion, t, strength=1.0):

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(
            0.0, min(1.0, strength)
        )

        rotation = evaluate_motion(
            motion, t
        )

        apply_head_rotation(
            self.head,
            rotation,
            self.intensity * strength
        )

        return tuple(
            self.head.rotation_euler
        )

    def apply_emotion(
        self,
        emotion,
        t,
        role="speaker",
        strength=1.0
    ):

        emotion = str(emotion).lower()

        if role == "speaker":

            allowed = {
                "neutral",
                "talking",
                "angry",
                "confused",
                "happy",
                "surprised",
                "sad",
                "idle"
            }

            motion = (
                emotion
                if emotion in allowed
                else "talking"
            )

        elif role == "listener":

            motion = LISTENER_REACTIONS.get(
                emotion,
                "listen_neutral"
            )

        elif role == "idle":

            motion = "idle"

        else:

            raise ValueError(
                f"Unknown role: {role}"
            )

        return self.apply(
            motion, t, strength
        )

    def apply_blended(
        self,
        motion,
        local_time,
        global_time,
        weight
    ):

        rotation = blend_motion(
            motion,
            local_time,
            global_time,
            weight
        )

        apply_head_rotation(
            self.head,
            rotation,
            self.intensity
        )

        return tuple(
            self.head.rotation_euler
        )

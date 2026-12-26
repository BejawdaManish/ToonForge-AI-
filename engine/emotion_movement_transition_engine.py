import math

from emotion_posture_profile_engine import EmotionPostureProfile

from emotion_gesture_profile_engine import EmotionGestureProfile

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)


from emotional_turning_upper_body_engine import (
    EmotionalTurningUpperBodyEngine
)


class EmotionMovementTransitionEngine:

    CHANNELS = (
        "walking_multiplier",
        "arm_swing_multiplier",
        "torso_motion_multiplier",
        "turning_bias",
        "head_motion_multiplier"
    ) + EmotionGestureProfile.CHANNELS + EmotionPostureProfile.CHANNELS

    def __init__(self, duration=0.4):

        if isinstance(duration, bool):
            raise ValueError("Invalid transition duration")

        self.duration = float(duration)

        if (
            not math.isfinite(self.duration)
            or self.duration <= 0.0
        ):
            raise ValueError("Invalid transition duration")

        self.current = self.profile("neutral")
        self.start = dict(self.current)
        self.target = dict(self.current)

        self.elapsed = self.duration

    @classmethod
    def profile(cls, emotion, strength=1.0):

        result = EmotionMovementProfile.evaluate(
            emotion,
            strength
        )

        upper_body = EmotionalTurningUpperBodyEngine.profile(
            emotion,
            strength
        )

        result["head_motion_multiplier"] = (
            upper_body["head_multiplier"]
        )

        gesture = EmotionGestureProfile.evaluate(
            emotion,
            strength
        )

        result.update({
            channel: gesture[channel]
            for channel in EmotionGestureProfile.CHANNELS
        })

        posture = EmotionPostureProfile.evaluate(
            emotion,
            strength
        )

        result.update({
            channel: posture[channel]
            for channel in EmotionPostureProfile.CHANNELS
        })

        return {
            key: result[key]
            for key in cls.CHANNELS
        }

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        weight = value ** 3 * (
            10.0 - 15.0 * value + 6.0 * value ** 2
        )

        return max(0.0, min(1.0, weight))

    def set_target(self, emotion, strength=1.0):

        target = self.profile(
            emotion,
            strength
        )

        if target == self.target:
            return False

        self.start = dict(self.current)
        self.target = target
        self.elapsed = 0.0

        return True

    def evaluate(self, dt):

        if isinstance(dt, bool):
            raise ValueError("Invalid time step")

        dt = float(dt)

        if not math.isfinite(dt) or dt < 0.0:
            raise ValueError("Invalid time step")

        self.elapsed = min(
            self.duration,
            self.elapsed + dt
        )

        progress = self.elapsed / self.duration

        weight = self.smooth(progress)

        if progress >= 1.0:

            self.current = dict(self.target)

        else:

            self.current = {
                key: (
                    max(
                        min(self.start[key], self.target[key]),
                        min(
                            max(self.start[key], self.target[key]),
                            self.start[key]
                            + (
                                self.target[key]
                                - self.start[key]
                            ) * weight
                        )
                    )
                )
                for key in self.CHANNELS
            }

        return {
            **self.current,
            "progress": progress,
            "transition_weight": weight,
            "completed": progress >= 1.0
        }

    def reset(self, emotion="neutral", strength=1.0):

        self.current = self.profile(
            emotion,
            strength
        )

        self.start = dict(self.current)
        self.target = dict(self.current)
        self.elapsed = self.duration

    def statistics(self):

        return {
            "transition_duration": self.duration,
            "channels": len(self.CHANNELS),
            "quintic_interpolation": True,
            "interrupted_transition_support": True,
            "repeated_target_protection": True,
            "blender_independent": True
        }

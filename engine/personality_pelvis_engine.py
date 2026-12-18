import math

from pelvis_weight_shift_engine import PelvisWeightShiftEngine
from pelvis_calibration_engine import PelvisCalibrationEngine


class PersonalityPelvisEngine:

    PERSONALITY_INTENSITY = {
        "energetic": 1.0,
        "confident": 0.75,
        "friendly": 0.8,
        "intelligent": 0.6,
        "calm": 0.4,
        "strict": 0.55,
        "adventurous": 0.9
    }

    def __init__(
        self,
        rig,
        actor,
        profile,
        phase_offset=0.0
    ):

        self.rig = rig
        self.actor = actor
        self.profile = profile

        if profile.type not in self.PERSONALITY_INTENSITY:
            raise ValueError("Unknown personality")

        self.calibration = PelvisCalibrationEngine(
            rig, actor
        ).measure()

        self.intensity = (
            self.PERSONALITY_INTENSITY[profile.type]
            * profile.gesture_intensity
        )

        self.engine = PelvisWeightShiftEngine(
            body_height=self.calibration["body_height"],
            intensity=self.intensity,
            motion_speed=profile.motion_speed,
            phase_offset=phase_offset
        )

    def evaluate(
        self,
        dt,
        role="idle",
        emotion="neutral",
        strength=1.0
    ):

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        if role == "speaker":

            if not self.profile.enabled("gestures"):
                strength = 0.0

        elif role == "listener":

            if not self.profile.enabled("listener_reactions"):
                strength = 0.0

        result = self.engine.evaluate(
            dt,
            role=role,
            emotion=emotion,
            strength=strength
        )

        height = self.calibration["body_height"]

        original_limits = (
            height * 0.008,
            height * 0.003,
            height * 0.002
        )

        adaptive_limits = self.calibration[
            "location_limits"
        ]

        location = tuple(
            value * min(1.0, adaptive / original)
            for value, adaptive, original in zip(
                result["location_offset"],
                adaptive_limits,
                original_limits
            )
        )

        rotation = tuple(
            max(-limit, min(limit, value))
            for value, limit in zip(
                result["rotation_offset"],
                self.calibration["rotation_limits"]
            )
        )

        return {
            **result,
            "location_offset": location,
            "rotation_offset": rotation,
            "personality": self.profile.type,
            "personality_intensity": self.intensity,
            "motion_speed": self.profile.motion_speed
        }

    def reset(self):

        self.engine.reset()

    def statistics(self):

        return {
            "personality": self.profile.type,
            "intensity": self.intensity,
            "motion_speed": self.profile.motion_speed,
            "body_height": self.calibration["body_height"],
            "location_limits": self.calibration[
                "location_limits"
            ],
            "rotation_limits": self.calibration[
                "rotation_limits"
            ],
            "adaptive_pelvis": True,
            "personality_aware": True,
            "role_aware": True,
            "emotion_aware": True,
            "non_destructive_evaluation": True
        }
import math

from dynamic_standing_profile_engine import (
    DynamicStandingProfileEngine
)

from natural_weight_transfer_engine import (
    NaturalWeightTransferEngine
)

from relaxed_knee_pelvis_engine import (
    RelaxedKneePelvisEngine
)

from breathing_posture_coordination_engine import (
    BreathingPostureCoordinationEngine
)


class UnifiedDynamicStandingEngine:

    def __init__(self, personality, phase_offset=0.0):

        self.personality = personality

        self.transfer = NaturalWeightTransferEngine(
            personality,
            phase_offset=phase_offset
        )

        self.coordination = RelaxedKneePelvisEngine(
            personality
        )

        self.breathing = BreathingPostureCoordinationEngine(
            personality
        )

    def evaluate(
        self,
        dt,
        role="idle",
        strength=1.0,
        emotion_profile=None
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, strength)
        ):
            raise ValueError("Invalid standing input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        strength = max(0.0, min(1.0, strength))

        weight_multiplier = 1.0
        standing_multiplier = 1.0
        asymmetry_multiplier = 1.0

        if emotion_profile is not None:

            weight_multiplier = float(
                emotion_profile["weight_shift_multiplier"]
            )

            standing_multiplier = float(
                emotion_profile["standing_strength_multiplier"]
            )

            asymmetry_multiplier = float(
                emotion_profile["standing_asymmetry_multiplier"]
            )

            for value in (
                weight_multiplier,
                standing_multiplier,
                asymmetry_multiplier
            ):

                if not math.isfinite(value):
                    raise ValueError("Invalid emotion profile")

                if not 0.5 <= value <= 1.5:
                    raise ValueError("Emotion outside limits")

        posture_strength = min(
            1.0,
            strength * standing_multiplier
        )

        profile = DynamicStandingProfileEngine.evaluate(
            self.personality,
            role=role,
            strength=posture_strength
        )

        transfer = self.transfer.evaluate(
            dt=dt,
            role=role,
            strength=strength,
            emotion_multiplier=weight_multiplier
        )

        coordination = self.coordination.evaluate(
            dt=dt,
            bias=transfer["bias"],
            role=role,
            strength=posture_strength
        )

        breathing = self.breathing.evaluate(
            dt=dt,
            role=role,
            bias=transfer["bias"],
            strength=posture_strength
        )

        return {
            "personality": self.personality,
            "role": role,
            "bias": transfer["bias"],
            "left_weight": transfer["left_weight"],
            "right_weight": transfer["right_weight"],
            "transfer_stage": transfer["stage"],
            "phase": transfer["phase"],
            "knee_strength": coordination["knee_strength"],
            "breathing_intensity": breathing["breathing_intensity"],
            "asymmetry": min(
                1.0,
                profile["asymmetry"] * asymmetry_multiplier
            ),
            "emotion_enabled": emotion_profile is not None
        }

    def reset(self):

        self.transfer.reset()
        self.coordination.reset()
        self.breathing.reset()

    def statistics(self):

        return {
            "personality": self.personality,
            "dynamic_standing": True,
            "natural_weight_transfer": True,
            "adaptive_knee_strength": True,
            "breathing_coordination": True,
            "emotional_integration": True,
            "direct_geometry_modification": False,
            "physical_foot_locking": False,
            "external_api_required": False
        }

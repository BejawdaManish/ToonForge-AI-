import bpy
import math

from natural_weight_shift_engine import (
    NaturalWeightShiftEngine
)

from weight_shift_leg_engine import (
    WeightShiftLegEngine
)

from torso_counterbalance_engine import (
    TorsoCounterbalanceEngine
)

from personality_weight_shift_engine import (
    PersonalityWeightShiftEngine
)

from personality_standing_engine import (
    resolve_standing_profile
)

from weight_shift_engine import WeightShiftEngine


class FullBodyWeightShiftEngine:

    ROLE_WEIGHTS = {
        "speaker": 1.0,
        "listener": 0.65,
        "idle": 0.45
    }

    RESPONSE_SPEED = 4.0

    def __init__(self, actor):

        self.actor = actor

        profile = resolve_standing_profile(
            actor["character_id"]
        )

        self.personality = profile["personality"]

        self.intensity, self.period = (
            PersonalityWeightShiftEngine.SETTINGS[
                self.personality
            ]
        )

        self.pelvis_engine = NaturalWeightShiftEngine(
            actor
        )

        self.leg_engine = WeightShiftLegEngine(
            actor
        )

        self.torso_engine = TorsoCounterbalanceEngine(
            actor
        )

        self.torso = actor["rig"]["torso"]

        self.base_rotation = tuple(
            self.torso.rotation_euler
        )

        self.phase = 0.0
        self.strength = 0.0

    def evaluate(
        self,
        dt,
        role="idle",
        intensity=1.0,
        motion_speed=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (
                dt,
                intensity,
                motion_speed
            )
        ):
            raise ValueError("Invalid motion input")

        if dt <= 0 or motion_speed <= 0:
            raise ValueError("Invalid motion timing")

        if role not in self.ROLE_WEIGHTS:
            raise ValueError("Invalid actor role")

        intensity = max(
            0.0, min(1.0, intensity)
        )

        target_strength = (
            self.intensity
            * self.ROLE_WEIGHTS[role]
            * intensity
        )

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.strength += (
            target_strength - self.strength
        ) * alpha

        self.phase = (
            self.phase
            + 2.0 * math.pi
            * dt * motion_speed
            / self.period
        ) % (2.0 * math.pi)

        bias = (
            math.sin(self.phase)
            * self.strength
            * 0.5
        )

        return {
            **WeightShiftEngine.from_bias(bias),
            "personality": self.personality,
            "role": role,
            "phase": self.phase,
            "strength": self.strength
        }

    def apply(
        self,
        dt,
        role="idle",
        intensity=1.0,
        motion_speed=1.0,
        base_rotation=None,
        dynamic_target=None
    ):

        if dynamic_target is None:

            target = self.evaluate(
                dt,
                role,
                intensity,
                motion_speed
            )

        else:

            target = {
                **WeightShiftEngine.from_bias(
                    dynamic_target["bias"]
                ),
                **dynamic_target
            }

        bias = target["bias"]

        if base_rotation is None:
            base_rotation = self.base_rotation

        knee_strength = (
            dynamic_target["knee_strength"]
            if dynamic_target is not None
            else 0.65
        )

        legs = self.leg_engine.apply(
            bias,
            dt,
            strength=knee_strength
        )

        torso = self.torso_engine.apply(
            bias,
            dt,
            base_rotation,
            strength=0.65
        )

        pelvis = self.pelvis_engine.apply(
            bias,
            dt
        )

        bpy.context.view_layer.update()

        measured = (
            self.pelvis_engine.distribution.evaluate()
        )

        return {
            "target": target,
            "legs": legs,
            "torso": torso,
            "pelvis": pelvis,
            "measured": measured,
            "weight_error": abs(
                target["right_weight"]
                - measured["right_weight"]
            ),
            "stable": measured["stable"],
            "contact_count": measured["contact_count"]
        }

    def reset(self):

        self.phase = 0.0
        self.strength = 0.0

        self.pelvis_engine.reset()
        self.leg_engine.reset()
        self.torso_engine.reset()

        self.torso.rotation_euler = (
            self.base_rotation
        )

        bpy.context.view_layer.update()

    def statistics(self):

        return {
            "personality": self.personality,
            "intensity": self.intensity,
            "period": self.period,
            "role_aware": True,
            "pelvis": self.pelvis_engine.statistics(),
            "legs": self.leg_engine.statistics(),
            "torso": self.torso_engine.statistics(),
            "foot_locking": False
        }

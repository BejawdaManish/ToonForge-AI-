import math

from natural_breathing_engine import NaturalBreathingEngine


class AbdominalBreathingEngine:

    MAXIMUM_WIDTH_EXPANSION = 0.004
    MAXIMUM_DEPTH_EXPANSION = 0.012

    PHASE_DELAY = 0.035
    RESPONSE_SPEED = 8.0

    def __init__(self):

        self.reset()

    def reset(self):

        self.expansion = 0.0

    def evaluate(
        self,
        phase,
        dt,
        strength=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (phase, dt, strength)
        ):
            raise ValueError("Invalid abdominal input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        strength = max(0.0, min(1.0, strength))

        delayed_phase = (
            phase - self.PHASE_DELAY
        ) % 1.0

        cycle = NaturalBreathingEngine.sample(
            delayed_phase
        )

        target = cycle["expansion"] * strength

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.expansion += (
            target - self.expansion
        ) * alpha

        weight = max(
            0.0,
            min(1.0, self.expansion)
        )

        return {
            "phase": phase % 1.0,
            "delayed_phase": delayed_phase,
            "state": cycle["state"],
            "expansion": weight,
            "target_expansion": target,
            "strength": strength,

            "abdomen_scale": (
                1.0 + self.MAXIMUM_WIDTH_EXPANSION * weight,
                1.0 + self.MAXIMUM_DEPTH_EXPANSION * weight,
                1.0
            )
        }

    def statistics(self):

        return {
            "abdominal_breathing": True,
            "phase_delay": self.PHASE_DELAY,
            "smooth_expansion": True,
            "bounded_expansion": True,
            "vertical_scaling": False,
            "geometry_application": False
        }

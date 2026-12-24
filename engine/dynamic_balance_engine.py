import math

from center_of_mass_engine import CenterOfMassEngine
from foot_support_engine import FootSupportEngine


class DynamicBalanceEngine:

    def __init__(
        self,
        actor,
        safety_margin=0.06,
        prediction_time=0.15,
        maximum_correction=0.12
    ):

        parameters = (
            safety_margin,
            prediction_time,
            maximum_correction
        )

        if not all(
            math.isfinite(v) and v > 0
            for v in parameters
        ):
            raise ValueError("Invalid balance parameters")

        self.actor = actor

        self.mass_engine = CenterOfMassEngine(actor)
        self.support_engine = FootSupportEngine(actor)

        self.safety_margin = safety_margin
        self.prediction_time = prediction_time
        self.maximum_correction = maximum_correction

        self.previous_projection = None
        self.velocity = (0.0, 0.0)

    def reset(self):

        self.previous_projection = None
        self.velocity = (0.0, 0.0)

    def evaluate(self, dt=1.0 / 30.0):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        mass = self.mass_engine.evaluate()

        projection = mass["ground_projection"]

        if self.previous_projection is not None:

            raw_velocity = tuple(
                (current - previous) / dt
                for current, previous in zip(
                    projection,
                    self.previous_projection
                )
            )

            alpha = 1.0 - math.exp(-10.0 * dt)

            self.velocity = tuple(
                old + alpha * (new - old)
                for old, new in zip(
                    self.velocity,
                    raw_velocity
                )
            )

        self.previous_projection = projection

        predicted = tuple(
            position + velocity * self.prediction_time
            for position, velocity in zip(
                projection,
                self.velocity
            )
        )

        support = self.support_engine.evaluate(
            projection
        )

        prediction = self.support_engine.evaluate(
            predicted
        )

        margin = min(
            support["balance_margin"],
            prediction["balance_margin"]
        )

        if margin < 0.0:
            state = "UNSTABLE"

        elif margin < self.safety_margin:
            state = "AT_RISK"

        else:
            state = "STABLE"

        risk = max(
            0.0,
            min(
                1.0,
                1.0 - margin / self.safety_margin
            )
        )

        center = support["support_center"]

        correction = (0.0, 0.0)

        if state != "STABLE":

            dx = center[0] - predicted[0]
            dy = center[1] - predicted[1]

            distance = math.hypot(dx, dy)

            if distance > 1e-8:

                magnitude = min(
                    distance,
                    self.maximum_correction * risk
                )

                correction = (
                    dx / distance * magnitude,
                    dy / distance * magnitude
                )

        return {
            "character": self.actor["character_id"],
            "state": state,
            "risk": risk,
            "center_of_mass": mass["world_center"],
            "projection": projection,
            "predicted_projection": predicted,
            "velocity": self.velocity,
            "current_margin": support["balance_margin"],
            "predicted_margin": prediction["balance_margin"],
            "balance_margin": margin,
            "contact_count": support["contact_count"],
            "support_center": center,
            "correction": correction,
            "correction_magnitude": math.hypot(*correction)
        }

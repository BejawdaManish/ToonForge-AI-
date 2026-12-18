import math


class OrientationTransitionEngine:

    CHANNELS = (
        "head_yaw",
        "head_pitch",
        "torso_yaw",
        "torso_pitch"
    )

    LIMITS = {
        "head_yaw": 45.0,
        "head_pitch": 15.0,
        "torso_yaw": 25.0,
        "torso_pitch": 5.0
    }

    SPEEDS = {
        "head_yaw": 90.0,
        "head_pitch": 60.0,
        "torso_yaw": 45.0,
        "torso_pitch": 25.0
    }

    def __init__(
        self,
        head_response=0.18,
        torso_response=0.35
    ):

        if not all(
            math.isfinite(v) and v > 0
            for v in (head_response, torso_response)
        ):
            raise ValueError("Invalid response time")

        self.head_response = head_response
        self.torso_response = torso_response

        self.reset()

    def reset(self):

        self.states = {
            key: 0.0
            for key in self.CHANNELS
        }

    def update(
        self,
        target,
        dt,
        motion_speed=1.0
    ):

        if not all(
            math.isfinite(v) and v > 0
            for v in (dt, motion_speed)
        ):
            raise ValueError("Invalid timing")

        desired = {}

        for key in self.CHANNELS:

            value = float(target[key])

            if not math.isfinite(value):
                raise ValueError("Invalid rotation")

            limit = self.LIMITS[key]

            desired[key] = max(
                -limit,
                min(limit, value)
            )

        result = {}
        velocities = {}

        for key in self.CHANNELS:

            previous = self.states[key]

            response = (
                self.head_response
                if key.startswith("head")
                else self.torso_response
            )

            alpha = 1.0 - math.exp(
                -dt * motion_speed / response
            )

            delta = (
                desired[key] - previous
            ) * alpha

            maximum_step = (
                self.SPEEDS[key]
                * motion_speed
                * dt
            )

            delta = max(
                -maximum_step,
                min(maximum_step, delta)
            )

            result[key] = previous + delta

            velocities[key] = delta / dt

        self.states = dict(result)

        return {
            **result,

            "head_rotation": (
                math.radians(-result["head_pitch"]),
                0.0,
                math.radians(result["head_yaw"])
            ),

            "torso_rotation": (
                math.radians(-result["torso_pitch"]),
                0.0,
                math.radians(result["torso_yaw"])
            ),

            "velocities": velocities
        }

    def statistics(self):

        return {
            "channels": len(self.CHANNELS),
            "head_response": self.head_response,
            "torso_response": self.torso_response,
            "rotation_limits": dict(self.LIMITS),
            "base_speed_limits": dict(self.SPEEDS),
            "independent_transitions": True
        }
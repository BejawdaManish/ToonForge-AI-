
import math
import os


class GazeTransitionEngine:

    SIDES = ("Left", "Right")

    def __init__(
        self,
        response_time=0.12,
        maximum_speed=100.0
    ):

        if not all(
            math.isfinite(v) and v > 0
            for v in (response_time, maximum_speed)
        ):
            raise ValueError(
                "Invalid transition parameters"
            )

        self.response_time = response_time
        self.maximum_speed = maximum_speed

        self.reset()

    def reset(self):

        self.states = {
            side: {
                "yaw": 0.0,
                "pitch": 0.0
            }
            for side in self.SIDES
        }

    def update_eye(
        self,
        side,
        yaw,
        pitch,
        dt,
        speed=1.0
    ):

        if side not in self.SIDES:
            raise ValueError("Invalid eye")

        if not all(
            math.isfinite(v)
            for v in (yaw, pitch, dt, speed)
        ):
            raise ValueError("Invalid gaze input")

        if dt <= 0 or speed <= 0:
            raise ValueError("Invalid timing")

        previous = self.states[side]

        alpha = 1.0 - math.exp(
            -dt * speed / self.response_time
        )

        delta_yaw = (
            yaw - previous["yaw"]
        ) * alpha

        delta_pitch = (
            pitch - previous["pitch"]
        ) * alpha

        distance = math.hypot(
            delta_yaw, delta_pitch
        )

        maximum_step = (
            self.maximum_speed * speed * dt
        )

        if distance > maximum_step:

            scale = maximum_step / distance

            delta_yaw *= scale
            delta_pitch *= scale

        result = {
            "yaw": previous["yaw"] + delta_yaw,
            "pitch": previous["pitch"] + delta_pitch
        }

        self.states[side] = result

        return dict(result)

    def apply(
        self,
        tracker,
        adaptive,
        personality,
        target,
        time,
        dt,
        role="speaker",
        emotion="neutral",
        phase_offset=0.0
    ):

        behaviour = personality.evaluate(
            time,
            role,
            emotion,
            phase_offset
        )

        targets = tracker.evaluate(target)

        results = {}

        for side, state in targets.items():

            yaw = 0.0
            pitch = 0.0

            if state["valid"]:

                if os.environ.get(
                    "TOONFORGE_NATURAL_GAZE", "0"
                ) == "1":

                    base = adaptive.evaluate(
                        side,
                        state["raw_yaw"],
                        state["raw_pitch"]
                    )

                    yaw = (
                        base["yaw"]
                        + behaviour["yaw_offset"]
                    )

                    pitch = (
                        base["pitch"]
                        + behaviour["pitch_offset"]
                    )

                else:

                    yaw = (
                        state["raw_yaw"]
                        + behaviour["yaw_offset"]
                    )

                    pitch = (
                        state["raw_pitch"]
                        + behaviour["pitch_offset"]
                    )

            safe = adaptive.evaluate(
                side, yaw, pitch
            )

            smooth = self.update_eye(
                side,
                safe["yaw"],
                safe["pitch"],
                dt,
                behaviour["motion_speed"]
            )

            results[side] = adaptive.apply_eye(
                side,
                smooth["yaw"],
                smooth["pitch"]
            )

            self.states[side] = {
                "yaw": results[side]["yaw"],
                "pitch": results[side]["pitch"]
            }

        return {
            "behaviour": behaviour,
            "eyes": results
        }

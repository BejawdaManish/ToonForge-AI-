import math

from contact_preserving_walking_engine import (
    ContactPreservingWalkingEngine
)

from emotional_gait_clock import (
    EmotionalGaitClock
)


class EmotionalContactWalkingEngine(
    ContactPreservingWalkingEngine
):

    def __init__(
        self,
        actor,
        speed_plan,
        fps,
        ground_height=None
    ):

        if speed_plan["emotion_movement"] is not True:
            raise ValueError("Emotional movement must be enabled")

        if speed_plan["actor_id"] != actor["actor_id"]:
            raise ValueError("Walking plan actor mismatch")

        duration = speed_plan["duration"]

        speed = speed_plan["resolved_speed_factor"]

        if (
            isinstance(speed, bool)
            or not math.isfinite(speed)
            or not 0.5 <= speed <= 1.5
        ):
            raise ValueError("Invalid resolved speed")

        clock = EmotionalGaitClock(
            duration,
            speed_plan["frame_speeds"],
            fps
        )

        super().__init__(
            actor,
            duration=duration,
            speed_factor=speed,
            ground_height=ground_height
        )

        self.original_transition = self.transition

        self.transition = clock

        self.resolved_speed_factor = speed

        self.speed_plan = {
            **speed_plan,
            "frame_speeds": dict(
                speed_plan["frame_speeds"]
            )
        }

    def evaluate(self, elapsed):

        result = super().evaluate(elapsed)

        result["emotion_movement"] = True

        result["resolved_speed_factor"] = (
            self.resolved_speed_factor
        )

        return result

    def statistics(self):

        return {
            **super().statistics(),
            "emotion_movement": True,
            "resolved_speed_factor":
                self.resolved_speed_factor,
            "emotional_gait_clock": True,
            "dynamic_gait_timing":
                not self.transition.constant_speed,
            "fixed_foot_placements": True,
            "original_walking_engine_reused": True,
            "gait_clock": self.transition.statistics()
        }

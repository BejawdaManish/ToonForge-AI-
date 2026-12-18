import math

from personality_transition_engine import (
    PersonalityTransitionEngine
)


class SmoothTransitionController:

    def __init__(self, profile):

        self.engine = PersonalityTransitionEngine(
            profile
        )

        self.reset()

    def reset(self):

        self.current_pose = None
        self.source_pose = None
        self.current_state = None
        self.transition_start = 0.0
        self.transition_duration = 0.0
        self.last_time = None

        self.transitions = 0
        self.interruptions = 0
        self.blended_frames = 0
        self.total_frames = 0

    @staticmethod
    def copy_pose(pose):

        return {
            name: tuple(rotation)
            for name, rotation in pose.items()
        }

    def evaluate(self, state, target_pose, t):

        if not math.isfinite(t) or t < 0:
            raise ValueError("Invalid transition time")

        if self.last_time is not None and t < self.last_time:
            raise ValueError("Non-monotonic transition time")

        target_pose = self.copy_pose(target_pose)

        self.engine.blender.validate_poses(
            target_pose, target_pose
        )

        state = tuple(state)

        self.total_frames += 1

        if self.current_pose is None:

            self.current_pose = target_pose
            self.current_state = state
            self.last_time = t

            return self.copy_pose(
                self.current_pose
            )

        if state != self.current_state:

            if (
                self.transition_duration > 0
                and t - self.transition_start
                < self.transition_duration
            ):
                self.interruptions += 1

            self.source_pose = self.copy_pose(
                self.current_pose
            )

            self.transition_duration = (
                self.engine.required_duration(
                    self.source_pose,
                    target_pose
                )
            )

            self.transition_start = t
            self.current_state = state
            self.transitions += 1

        elapsed = t - self.transition_start

        if (
            self.source_pose is not None
            and elapsed < self.transition_duration
        ):

            result = self.engine.blend(
                self.source_pose,
                target_pose,
                elapsed,
                self.transition_duration
            )

            self.current_pose = result["pose"]

            self.blended_frames += 1

        else:

            self.current_pose = target_pose
            self.source_pose = None

        self.last_time = t

        return self.copy_pose(
            self.current_pose
        )

    def statistics(self):

        return {
            "transitions": self.transitions,
            "interruptions": self.interruptions,
            "blended_frames": self.blended_frames,
            "total_frames": self.total_frames
        }

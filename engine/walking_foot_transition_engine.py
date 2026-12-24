import math

from mathutils import Vector


class WalkingFootTransitionEngine:

    SIDES = ("Left", "Right")

    def __init__(self, walking_engine):

        self.engine = walking_engine

        self.standing_targets = {}

        for side in self.SIDES:

            target = (
                walking_engine.ankle_rest[side].copy()
            )

            self.standing_targets[side] = (
                self.correct_clearance(
                    side,
                    target,
                    0.0
                )
            )

    def correct_clearance(
        self,
        side,
        target,
        clearance
    ):

        target = target.copy()

        lowest = min(
            (target @ point).z
            for point in self.engine.sole_points[side]
        )

        target.translation.z += (
            self.engine.ground_height
            + clearance
            - lowest
        )

        return target

    def standing_target(
        self,
        side,
        root_offset=None
    ):

        target = self.standing_targets[side].copy()

        if root_offset is not None:

            target.translation += Vector(root_offset)

        return self.correct_clearance(
            side,
            target,
            0.0
        )

    def evaluate(self, walking_data, transition):

        weight = transition["motion_weight"]

        if (
            not math.isfinite(weight)
            or not 0.0 <= weight <= 1.0
        ):

            raise ValueError(
                "Invalid foot transition weight"
            )

        root_offset = walking_data["root_offset"]

        targets = {}
        clearances = {}

        for side in self.SIDES:

            standing = self.standing_target(
                side,
                root_offset
            )

            walking = walking_data["targets"][side]

            target = standing.lerp(
                walking,
                weight
            )

            lift = walking_data["walking"]["feet"][side][
                "lift_height"
            ]

            clearance = lift * weight

            targets[side] = self.correct_clearance(
                side,
                target,
                clearance
            )

            clearances[side] = clearance

        return {
            "targets": targets,
            "clearances": clearances,
            "root_offset": root_offset.copy(),
            "motion_weight": weight,
            "standing": weight == 0.0
        }

import math

from mathutils import Vector

from orientation_solver_engine import (
    OrientationSolverEngine
)


class WorldSpaceOrientationEngine:

    def __init__(self, rig):

        self.rig = rig

        self.root = rig["root"]
        self.head = rig["head"]
        self.torso = rig["torso"]

        self.solver = OrientationSolverEngine()

    def world_to_local(self, direction):

        vector = Vector(direction)

        if len(vector) != 3:
            raise ValueError("Expected 3D direction")

        if not all(math.isfinite(v) for v in vector):
            raise ValueError("Invalid direction")

        if vector.length <= 1e-8:
            raise ValueError("Zero direction")

        rotation = (
            self.root.matrix_world.to_quaternion()
        )

        local = (
            rotation.inverted()
            @ vector.normalized()
        )

        return local.normalized()

    def evaluate_direction(
        self,
        direction,
        strength=1.0
    ):

        local = self.world_to_local(direction)

        result = self.solver.evaluate(
            local,
            strength
        )

        return {
            **result,
            "world_direction": tuple(
                Vector(direction).normalized()
            ),
            "local_direction": tuple(local)
        }

    def evaluate_target(
        self,
        target,
        strength=1.0,
        origin=None
    ):

        if origin is None:

            origin = (
                self.head.matrix_world.translation
            )

        origin = Vector(origin)
        target = Vector(target)

        if len(origin) != 3 or len(target) != 3:
            raise ValueError("Expected 3D positions")

        direction = target - origin

        result = self.evaluate_direction(
            direction,
            strength
        )

        return {
            **result,
            "origin": tuple(origin),
            "target": tuple(target),
            "distance": direction.length
        }

    def statistics(self):

        return {
            **self.solver.statistics(),
            "world_space_conversion": True,
            "root_relative_orientation": True,
            "target_tracking": True,
            "non_destructive_evaluation": True
        }
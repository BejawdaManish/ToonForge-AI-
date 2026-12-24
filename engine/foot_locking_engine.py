import bpy
import math

from mathutils import Vector


class FootLockingEngine:

    SIDES = ("Left", "Right")

    def __init__(self, actor):

        self.actor = actor

        self.ankles = {
            side: actor["leg_rig"].controllers[
                f"{side}_Ankle_Controller"
            ]
            for side in self.SIDES
        }

        self.reset()

    def reset(self):

        self.locks = {
            side: None
            for side in self.SIDES
        }

        self.acquisitions = 0
        self.releases = 0

    def require_side(self, side):

        if side not in self.SIDES:
            raise ValueError("Invalid foot side")

    def acquire(self, side):

        self.require_side(side)

        if self.locks[side] is not None:
            return False

        matrix = (
            self.ankles[side].matrix_world.copy()
        )

        if not all(
            math.isfinite(value)
            for row in matrix
            for value in row
        ):
            raise ValueError("Invalid ankle transform")

        self.locks[side] = matrix

        self.acquisitions += 1

        return True

    def release(self, side):

        self.require_side(side)

        if self.locks[side] is None:
            return False

        self.locks[side] = None

        self.releases += 1

        return True

    def evaluate_foot(
        self,
        side,
        contact,
        intended_planted=None
    ):

        self.require_side(side)

        if intended_planted is None:

            should_lock = bool(
                contact["contact"]
            )

        else:

            should_lock = bool(
                intended_planted
            ) and (
                self.locks[side] is not None
                or contact["contact"]
            )

        acquired = False
        released = False

        if should_lock:

            acquired = self.acquire(side)

        else:

            released = self.release(side)

        current = (
            self.ankles[side].matrix_world.copy()
        )

        target = self.locks[side]

        if target is None:

            return {
                "side": side,
                "locked": False,
                "acquired": acquired,
                "released": released,
                "target_position": None,
                "target_rotation": None,
                "position_error": 0.0,
                "rotation_error": 0.0,
                "correction": (0.0, 0.0, 0.0)
            }

        correction = (
            target.translation
            - current.translation
        )

        rotation_error = (
            current.to_quaternion()
            .rotation_difference(
                target.to_quaternion()
            ).angle
        )

        rotation_error = min(
            rotation_error,
            abs(2.0 * math.pi - rotation_error)
        )

        return {
            "side": side,
            "locked": True,
            "acquired": acquired,
            "released": released,
            "target_position": tuple(
                target.translation
            ),
            "target_rotation": tuple(
                target.to_quaternion()
            ),
            "position_error": correction.length,
            "rotation_error": rotation_error,
            "correction": tuple(correction)
        }

    def evaluate(
        self,
        contacts,
        intended_planted=None
    ):

        bpy.context.view_layer.update()

        intended_planted = (
            intended_planted or {}
        )

        feet = {
            side: self.evaluate_foot(
                side,
                contacts["feet"][side],
                intended_planted.get(side)
            )
            for side in self.SIDES
        }

        locked = [
            side
            for side, result in feet.items()
            if result["locked"]
        ]

        return {
            "feet": feet,
            "locked_feet": locked,
            "locked_count": len(locked),
            "maximum_position_error": max(
                result["position_error"]
                for result in feet.values()
            ),
            "maximum_rotation_error": max(
                result["rotation_error"]
                for result in feet.values()
            ),
            "acquisitions": self.acquisitions,
            "releases": self.releases
        }

    def get_target(self, side):

        self.require_side(side)

        target = self.locks[side]

        return (
            target.copy()
            if target is not None
            else None
        )

    def statistics(self):

        return {
            "world_space_targets": True,
            "persistent_foot_targets": True,
            "independent_foot_locking": True,
            "position_tracking": True,
            "rotation_tracking": True,
            "planned_contact_support": True,
            "automatic_release": True,
            "inverse_kinematics": False,
            "physical_pose_correction": False
        }

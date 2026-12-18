
import math
import bpy

from mathutils import Vector


class WorldSpaceGazeEngine:

    def __init__(self, gaze_engine):

        self.gaze = gaze_engine

        self.yaw_limit = 12.0
        self.pitch_limit = 8.0

    @staticmethod
    def clamp(value, limit):

        return max(-limit, min(limit, value))

    def evaluate_eye(self, side, target):

        target = Vector(target)

        if len(target) != 3:

            raise ValueError("Expected a 3D target")

        if not all(math.isfinite(v) for v in target):

            raise ValueError("Invalid gaze target")

        controller = self.gaze.controls[side]

        parent = controller.parent

        origin = controller.matrix_world.translation

        direction = target - origin

        if direction.length < 0.000001:

            return {
                "side": side,
                "valid": False,
                "reason": "coincident_target",
                "yaw": 0.0,
                "pitch": 0.0,
                "limited": False
            }

        # Remove facial scaling from the reference
        # orientation, including blink compression.

        orientation = (
            parent.matrix_world.to_quaternion()
        )

        local = (
            orientation.inverted()
            @ direction.normalized()
        )

        # Character forward direction is -Y.

        forward = -local.y

        if forward <= 0.000001:

            return {
                "side": side,
                "valid": False,
                "reason": "outside_forward_hemisphere",
                "yaw": 0.0,
                "pitch": 0.0,
                "limited": False
            }

        raw_yaw = math.degrees(
            math.atan2(local.x, forward)
        )

        raw_pitch = math.degrees(
            math.atan2(
                local.z,
                math.hypot(local.x, forward)
            )
        )

        yaw = self.clamp(
            raw_yaw, self.yaw_limit
        )

        pitch = self.clamp(
            raw_pitch, self.pitch_limit
        )

        limited = (
            abs(yaw - raw_yaw) > 0.000001
            or
            abs(pitch - raw_pitch) > 0.000001
        )

        return {
            "side": side,
            "valid": True,
            "origin": list(origin),
            "target": list(target),
            "distance": direction.length,
            "local_direction": list(local),
            "raw_yaw": raw_yaw,
            "raw_pitch": raw_pitch,
            "yaw": yaw,
            "pitch": pitch,
            "limited": limited
        }

    def evaluate(self, target):

        bpy.context.view_layer.update()

        return {
            side: self.evaluate_eye(side, target)
            for side in self.gaze.SIDES
        }

    def apply(self, target):

        result = self.evaluate(target)

        for side, state in result.items():

            self.gaze.set_rotation(
                side,
                yaw=state["yaw"],
                pitch=state["pitch"]
            )

        return result

    def look_at_object(self, obj):

        bpy.context.view_layer.update()

        return self.apply(
            obj.matrix_world.translation
        )

    def reset(self):

        self.gaze.reset()

    def statistics(self):

        return {
            "eyes": len(self.gaze.controls),
            "yaw_limit": self.yaw_limit,
            "pitch_limit": self.pitch_limit,
            "world_space_tracking": True,
            "independent_eye_origins": True
        }

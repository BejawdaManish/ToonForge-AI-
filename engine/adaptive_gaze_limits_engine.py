
import math

import bpy

from universal_facial_engine import geometry_center


class AdaptiveGazeLimitsEngine:

    SIDES = ("Left", "Right")

    def __init__(
        self,
        gaze_engine,
        safety_margin=0.65
    ):

        if not 0 < safety_margin <= 1:

            raise ValueError(
                "Invalid safety margin"
            )

        self.gaze = gaze_engine
        self.safety_margin = safety_margin
        self.limits = {}

        self.calibrate()

    @staticmethod
    def calculate_angle(clearance, radius):

        if radius <= 0:

            raise ValueError(
                "Invalid pupil radius"
            )

        ratio = max(
            0.0,
            min(1.0, clearance / radius)
        )

        return math.degrees(
            math.asin(ratio)
        )

    def calibrate(self):

        self.gaze.reset()

        bpy.context.view_layer.update()

        for side in self.SIDES:

            eye = self.gaze.get_object(
                f"{side}_Eye"
            )

            white = self.gaze.get_object(
                f"{side}_Eye_White"
            )

            iris = self.gaze.get_object(
                f"{side}_Eye_Iris"
            )

            pupil = self.gaze.get_object(
                f"{side}_Pupil"
            )

            radius = (
                geometry_center(pupil)
                - geometry_center(eye)
            ).length

            horizontal_clearance = max(
                0.0,
                (
                    white.dimensions.x
                    - iris.dimensions.x
                ) / 2.0
            )

            vertical_clearance = max(
                0.0,
                (
                    white.dimensions.z
                    - iris.dimensions.z
                ) / 2.0
            )

            horizontal_safe = (
                horizontal_clearance
                * self.safety_margin
            )

            vertical_safe = (
                vertical_clearance
                * self.safety_margin
            )

            yaw = min(
                12.0,
                self.calculate_angle(
                    horizontal_safe,
                    radius
                )
            )

            pitch = min(
                8.0,
                self.calculate_angle(
                    vertical_safe,
                    radius
                )
            )

            self.limits[side] = {
                "yaw_limit": yaw,
                "pitch_limit": pitch,
                "pupil_radius": radius,
                "horizontal_clearance":
                    horizontal_clearance,
                "vertical_clearance":
                    vertical_clearance,
                "horizontal_safe":
                    horizontal_safe,
                "vertical_safe":
                    vertical_safe
            }

    def evaluate(self, side, yaw, pitch):

        if not all(
            math.isfinite(v)
            for v in (yaw, pitch)
        ):

            raise ValueError(
                "Invalid gaze angles"
            )

        limits = self.limits[side]

        yaw_limit = limits["yaw_limit"]
        pitch_limit = limits["pitch_limit"]

        safe_yaw = max(
            -yaw_limit,
            min(yaw_limit, yaw)
        )

        safe_pitch = max(
            -pitch_limit,
            min(pitch_limit, pitch)
        )

        # Elliptical combined-motion envelope.

        if yaw_limit == 0:
            safe_yaw = 0.0

        if pitch_limit == 0:
            safe_pitch = 0.0

        magnitude = math.sqrt(
            (
                safe_yaw / yaw_limit
                if yaw_limit else 0.0
            ) ** 2
            +
            (
                safe_pitch / pitch_limit
                if pitch_limit else 0.0
            ) ** 2
        )

        if magnitude > 1.0:

            safe_yaw /= magnitude
            safe_pitch /= magnitude

        return {
            "side": side,
            "yaw": safe_yaw,
            "pitch": safe_pitch,
            "yaw_limit": yaw_limit,
            "pitch_limit": pitch_limit,
            "limited": (
                abs(safe_yaw - yaw) > 0.000001
                or
                abs(safe_pitch - pitch) > 0.000001
            )
        }

    def apply_eye(self, side, yaw, pitch):

        result = self.evaluate(
            side, yaw, pitch
        )

        self.gaze.set_rotation(
            side,
            yaw=result["yaw"],
            pitch=result["pitch"]
        )

        return result

    def apply(self, yaw, pitch):

        return {
            side: self.apply_eye(
                side, yaw, pitch
            )
            for side in self.SIDES
        }

    def reset(self):

        self.gaze.reset()

    def statistics(self):

        return {
            "safety_margin": self.safety_margin,
            "eyes": self.limits
        }

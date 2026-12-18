import bpy

from natural_gesture_engine import NaturalGestureEngine

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)


class AdaptiveAsymmetricGestureEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.natural = NaturalGestureEngine(
            rig,
            profile
        )

        self.controls = self.natural.controls

        self.controller_sides = {}

        for group in (
            "arms",
            "elbows",
            "hands"
        ):

            for side, obj in rig[group].items():

                self.controller_sides[obj.name] = side

        if len(self.controller_sides) != 6:
            raise RuntimeError(
                "Invalid gesture controller count"
            )

    def get_rest_pose(self):

        return self.natural.get_rest_pose()

    def reset(self):

        return self.natural.reset()

    def apply(
        self,
        gesture,
        t,
        style="balanced",
        strength=1.0,
        weights=None
    ):

        base = self.get_rest_pose()

        self.natural.apply(
            gesture,
            t,
            strength=1.0
        )

        target = {
            obj.name: tuple(obj.rotation_euler)
            for obj in self.controls
        }

        pose = AsymmetricGestureEngine.apply(
            base,
            target,
            self.controller_sides,
            style=style,
            strength=strength,
            weights=weights
        )

        for obj in self.controls:

            obj.rotation_euler = pose[obj.name]

        bpy.context.view_layer.update()

        return self.controls

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "controllers": len(self.controls),
            "styles": len(
                AsymmetricGestureEngine.STYLES
            ),
            "gestures_enabled":
                self.profile.enabled("gestures")
        }

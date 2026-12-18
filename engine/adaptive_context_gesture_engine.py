import math

from natural_gesture_engine import (
    NaturalGestureEngine
)

from adaptive_gesture_engine import (
    measure_proportions
)

from procedural_hand_gesture_engine import (
    ProceduralHandGestureEngine
)

from context_gesture_mapping_engine import (
    ContextGestureMappingEngine
)

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)


class AdaptiveContextGestureEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.natural = NaturalGestureEngine(
            rig,
            profile
        )

        self.controls = self.natural.controls

        self.proportions = measure_proportions(
            rig
        )

        self.library = (
            ProceduralHandGestureEngine
        )

        self.mapping = (
            ContextGestureMappingEngine
        )

        self.controller_map = {}

        for side in ("Left", "Right"):

            self.controller_map[
                f"{side}_shoulder"
            ] = rig["arms"][side]

            self.controller_map[
                f"{side}_elbow"
            ] = rig["elbows"][side]

            self.controller_map[
                f"{side}_wrist"
            ] = rig["hands"][side]

        if len(self.controller_map) != 6:

            raise ValueError(
                "Invalid gesture controller count"
            )

        self.scales = (
            self.build_proportion_scales()
        )

    @staticmethod
    def clamp(value, minimum, maximum):

        return max(
            minimum,
            min(maximum, value)
        )

    def build_proportion_scales(self):

        scales = {}

        root_inverse = (
            self.rig["root"]
            .matrix_world.inverted()
        )

        shoulders = {}

        for side in ("Left", "Right"):

            shoulder = root_inverse @ (
                self.rig["arms"][side]
                .matrix_world.translation
            )

            elbow = root_inverse @ (
                self.rig["elbows"][side]
                .matrix_world.translation
            )

            wrist = root_inverse @ (
                self.rig["hands"][side]
                .matrix_world.translation
            )

            shoulders[side] = shoulder

            upper = (elbow - shoulder).length

            forearm = (wrist - elbow).length

            total = upper + forearm

            if min(upper, forearm) <= 1e-6:

                raise ValueError(
                    "Invalid arm proportions"
                )

            reference_upper = math.hypot(
                0.45, 0.45
            )

            reference_forearm = math.hypot(
                0.15, 0.40
            )

            reference_total = (
                reference_upper
                + reference_forearm
            )

            raw = reference_total / total

            scales[f"{side}_shoulder"] = (
                self.clamp(raw, 0.75, 1.25)
            )

            scales[f"{side}_elbow"] = (
                self.clamp(
                    reference_forearm / forearm,
                    0.75,
                    1.25
                )
            )

            scales[f"{side}_wrist"] = (
                self.clamp(
                    math.sqrt(raw),
                    0.85,
                    1.15
                )
            )

        return scales

    def get_rest_pose(self):

        return self.natural.get_rest_pose()

    def reset(self):

        self.natural.reset()

    def evaluate(
        self,
        dialogue,
        t,
        role="speaker",
        strength=1.0,
        preferred_side="right",
        duration=None
    ):

        if not math.isfinite(t) or t < 0:

            raise ValueError(
                "Invalid animation time"
            )

        if not math.isfinite(strength):

            raise ValueError(
                "Invalid gesture strength"
            )

        strength = self.clamp(
            strength, 0.0, 1.0
        )

        enabled = self.profile.enabled(
            "gestures"
        )

        intensity = (
            self.profile.gesture_intensity
            if enabled else 0.0
        )

        mapping = self.mapping.from_dialogue(
            dialogue,
            role=role,
            strength_multiplier=(
                strength * intensity
            ),
            preferred_side=preferred_side,
            available_gestures=(
                self.library.GESTURES.keys()
            )
        )

        speed = self.profile.motion_speed

        if not math.isfinite(speed) or speed <= 0:

            raise ValueError(
                "Invalid personality speed"
            )

        effective_duration = (
            mapping["preferred_duration"] / speed
            if duration is None
            else duration
        )

        if (
            not math.isfinite(effective_duration)
            or effective_duration <= 0
        ):

            raise ValueError(
                "Invalid gesture duration"
            )

        offsets = self.library.evaluate(
            mapping["selected_gesture"],
            t * speed,
            duration=effective_duration * speed,
            strength=mapping["strength"]
        )

        weights = (
            AsymmetricGestureEngine.get_weights(
                mapping["style"]
            )
        )

        rest = self.get_rest_pose()

        rotations = {}

        limited_channels = 0

        for key, controller in (
            self.controller_map.items()
        ):

            side, joint = key.split("_", 1)

            base = rest[controller.name]

            offset = offsets[key]

            scale = self.scales[key]

            weight = weights[side]

            limit = self.library.LIMITS[joint]

            result = []

            for axis in range(3):

                raw = (
                    base[axis]
                    + offset[axis] * scale * weight
                )

                bounded = self.clamp(
                    raw,
                    -limit,
                    limit
                )

                if abs(raw - bounded) > 1e-9:

                    limited_channels += 1

                result.append(bounded)

            rotations[controller.name] = (
                tuple(result)
            )

        return {
            **mapping,
            "rotations": rotations,
            "effective_duration":
                effective_duration,
            "motion_speed": speed,
            "personality": self.profile.type,
            "gestures_enabled": enabled,
            "limited_channels": limited_channels
        }

    def apply(self, dialogue, t, **settings):

        import bpy

        result = self.evaluate(
            dialogue,
            t,
            **settings
        )

        for controller in self.controls:

            controller.rotation_euler = (
                result["rotations"][
                    controller.name
                ]
            )

        bpy.context.view_layer.update()

        return result

    def statistics(self):

        return {
            "character":
                self.profile.character_id,

            "personality":
                self.profile.type,

            "gesture_intensity":
                self.profile.gesture_intensity,

            "motion_speed":
                self.profile.motion_speed,

            "gestures_enabled":
                self.profile.enabled("gestures"),

            "supported_gestures":
                len(self.library.GESTURES),

            "controlled_joints":
                len(self.controller_map),

            "proportion_scales":
                self.scales
        }

import math
import os

from arm_rest_geometry_engine import ArmRestGeometryEngine

from personality_standing_engine import (
    resolve_standing_profile
)


class NaturalArmRelaxationEngine:

    # Shoulder spread, elbow bend, wrist tilt,
    # relaxation intensity, asymmetry.
    PROFILES = {
        "friendly":    (8, 12, 3, 0.85, 0.30),
        "energetic":   (10, 15, 4, 0.70, 0.45),
        "confident":   (9, 10, 2, 0.75, 0.20),
        "intelligent": (7, 11, 3, 0.85, 0.20),
        "calm":        (6, 10, 2, 1.00, 0.10),
        "strict":      (8, 7, 2, 0.60, 0.05),
        "adventurous": (10, 14, 4, 0.80, 0.50)
    }

    GROUPS = ("arms", "elbows", "hands")
    SIDES = ("Left", "Right")

    LIMITS = {
        "arms": 1.40,
        "elbows": 2.10,
        "hands": 0.70
    }

    def __init__(self, rig, character_id):

        self.rig = rig
        self.character_id = character_id

        profile = resolve_standing_profile(character_id)

        self.personality = profile["personality"]

        self.profile = self.PROFILES[self.personality]

        self.controls = [
            rig[group][side]
            for group in self.GROUPS
            for side in self.SIDES
        ]

        if len({obj.name for obj in self.controls}) != 6:
            raise ValueError("Invalid arm controllers")

        self.geometry_enabled = (
            os.getenv(
                "TOONFORGE_GEOMETRY_ARM_RELAXATION", "0"
            ) == "1"
        )

        self.rest_geometry = {}

        if self.geometry_enabled:
            self.capture_rest_geometry()

    def capture_rest_geometry(self):

        import bpy
        from mathutils import Vector

        bpy.context.view_layer.update()

        inverse = self.rig["root"].matrix_world.inverted()

        down = Vector((0, 0, -1))

        for side in self.SIDES:

            shoulder = inverse @ (
                self.rig["arms"][side].matrix_world.translation
            )

            elbow = inverse @ (
                self.rig["elbows"][side].matrix_world.translation
            )

            wrist = inverse @ (
                self.rig["hands"][side].matrix_world.translation
            )

            upper = elbow - shoulder
            lower = wrist - elbow

            if min(upper.length, lower.length) < 1e-8:
                raise ValueError("Invalid resting arm geometry")

            sign = -1 if side == "Left" else 1

            if (
                sign * upper.x <= 0
                or sign * lower.x >= 0
                or upper.z >= 0
                or lower.z >= 0
                or abs(upper.y) > upper.length * 0.01
                or abs(lower.y) > lower.length * 0.01
            ):
                raise ValueError(
                    f"Unsupported resting arm geometry: {side}"
                )

            self.rest_geometry[side] = {
                "upper_angle": math.degrees(upper.angle(down)),
                "forearm_angle": math.degrees(lower.angle(down))
            }

    @staticmethod
    def validate_strength(value):

        if isinstance(value, bool):
            raise ValueError("Invalid relaxation strength")

        value = float(value)

        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Invalid relaxation strength")

        return value

    def evaluate(
        self,
        strength=1.0,
        direction=1.0,
        emotion_profile=None
    ):

        strength = self.validate_strength(strength)

        direction = float(direction)

        if not math.isfinite(direction) or not -1 <= direction <= 1:
            raise ValueError("Invalid asymmetry direction")

        shoulder, elbow, wrist, relaxation, asymmetry = (
            self.profile
        )

        shoulder_factor = 1.0
        wrist_factor = 1.0

        if emotion_profile is not None:

            shoulder_factor = float(
                emotion_profile["shoulder_relaxation"]
            )

            wrist_factor = float(
                emotion_profile["hand_openness"]
            )

            for value in (shoulder_factor, wrist_factor):

                if not math.isfinite(value) or not 0.5 <= value <= 1.5:
                    raise ValueError("Invalid emotional relaxation")

        intensity = strength * relaxation

        shoulder *= shoulder_factor

        elbow *= 1.0 + (shoulder_factor - 1.0) * 0.5

        wrist *= wrist_factor

        pose = {}

        for side in self.SIDES:

            sign = -1 if side == "Left" else 1

            variation = sign * asymmetry * direction

            rotations = {
                "arms": (
                    2.0 + variation,
                    sign * (shoulder + variation * 2.0),
                    variation
                ),

                "elbows": (
                    -elbow + variation * 2.0,
                    -sign * 6.0,
                    0.0
                ),

                "hands": (
                    2.0,
                    -sign * wrist,
                    variation
                )
            }

            if self.geometry_enabled:

                geometry = self.rest_geometry[side]

                correction = ArmRestGeometryEngine.solve(
                    upper_angle=geometry["upper_angle"],
                    forearm_angle=geometry["forearm_angle"],
                    shoulder_spread=max(
                        5.0, shoulder + variation
                    ),
                    elbow_bend=max(
                        5.0, elbow + variation
                    ),
                    side=side
                )

                rotations["arms"] = (
                    0.0,
                    math.degrees(correction["shoulder_y"]),
                    0.0
                )

                rotations["elbows"] = (
                    0.0,
                    math.degrees(correction["elbow_y"]),
                    0.0
                )

            for group, degrees in rotations.items():

                obj = self.rig[group][side]

                limit = self.LIMITS[group]

                pose_intensity = (
                    strength
                    if self.geometry_enabled
                    and group in ("arms", "elbows")
                    else intensity
                )

                pose[obj.name] = tuple(
                    max(
                        -limit,
                        min(
                            limit,
                            math.radians(value) * pose_intensity
                        )
                    )
                    for value in degrees
                )

        return {
            "character": self.character_id,
            "personality": self.personality,
            "strength": intensity,
            "pose": pose
        }

    def apply(self, strength=1.0, direction=1.0, blend=1.0):

        import bpy

        blend = self.validate_strength(blend)

        result = self.evaluate(strength, direction)

        for obj in self.controls:

            current = tuple(obj.rotation_euler)

            target = result["pose"][obj.name]

            obj.rotation_euler = tuple(
                a + (b - a) * blend
                for a, b in zip(current, target)
            )

        bpy.context.view_layer.update()

        return result

    def statistics(self):

        return {
            "character": self.character_id,
            "personality": self.personality,
            "controllers": len(self.controls),
            "supported_personalities": len(self.PROFILES),
            "asymmetric_pose": True
        }

    ROLE_BLEND = {
        "idle": 1.0,
        "listener": 1.0,
        "speaker": 1.0
    }

    @classmethod
    def resolve_blend(
        cls,
        role,
        envelope=0.0,
        arm_weight=1.0
    ):

        if role not in cls.ROLE_BLEND:
            raise ValueError("Invalid conversational role")

        envelope = cls.validate_strength(envelope)
        arm_weight = cls.validate_strength(arm_weight)

        if role == "idle":
            return 1.0

        activity = envelope * arm_weight

        activity = max(0.0, min(1.0, activity))

        smooth_activity = (
            activity * activity * (3.0 - 2.0 * activity)
        )

        return cls.ROLE_BLEND[role] * (
            1.0 - smooth_activity
        )

    def apply_conversation(
        self,
        role,
        envelope=0.0,
        arm_weights=None,
        strength=1.0,
        direction=1.0,
        emotion_profile=None
    ):

        import bpy

        if arm_weights is None:
            arm_weights = {"Left": 1.0, "Right": 1.0}

        result = self.evaluate(
            strength,
            direction,
            emotion_profile=emotion_profile
        )

        blends = {
            side: self.resolve_blend(
                role,
                envelope,
                arm_weights[side]
            )
            for side in self.SIDES
        }

        for group in self.GROUPS:

            for side in self.SIDES:

                obj = self.rig[group][side]

                current = tuple(obj.rotation_euler)
                target = result["pose"][obj.name]

                blend = blends[side]

                obj.rotation_euler = tuple(
                    a + (b - a) * blend
                    for a, b in zip(current, target)
                )

        bpy.context.view_layer.update()

        return {
            **result,
            "role": role,
            "blends": blends
        }

import math

from personality_orientation_engine import (
    PersonalityOrientationEngine
)


class OrientationOverlayEngine:

    HEAD_LIMITS = (25.0, 20.0, 45.0)

    TORSO_LIMITS = (10.0, 10.0, 25.0)

    def __init__(self, rig, profile):

        self.rig = rig

        self.head = rig["head"]
        self.torso = rig["torso"]

        self.engine = PersonalityOrientationEngine(
            rig, profile
        )

    @staticmethod
    def blend(base, offset, limits):

        if not all(
            len(v) == 3
            for v in (base, offset, limits)
        ):
            raise ValueError("Expected three axes")

        result = []

        for original, addition, limit in zip(
            base, offset, limits
        ):

            if not all(
                math.isfinite(v)
                for v in (original, addition, limit)
            ):
                raise ValueError("Invalid rotation")

            limit = math.radians(limit)

            # Preserve baseline animation.
            # Restrict only the additional orientation.

            lower = min(-limit, original)
            upper = max(limit, original)

            combined = max(
                lower,
                min(upper, original + addition)
            )

            result.append(combined)

        return tuple(result)

    def evaluate(
        self,
        direction,
        dt,
        base_head,
        base_torso,
        role="listener",
        emotion="neutral",
        attention_strength=1.0
    ):

        orientation = self.engine.evaluate(
            direction,
            dt,
            role=role,
            emotion=emotion,
            attention_strength=attention_strength
        )

        head_rotation = self.blend(
            base_head,
            orientation["head_rotation"],
            self.HEAD_LIMITS
        )

        torso_rotation = self.blend(
            base_torso,
            orientation["torso_rotation"],
            self.TORSO_LIMITS
        )

        return {
            **orientation,

            "head_offset": tuple(
                actual - original
                for actual, original in zip(
                    head_rotation, base_head
                )
            ),

            "torso_offset": tuple(
                actual - original
                for actual, original in zip(
                    torso_rotation, base_torso
                )
            ),

            "head_rotation": head_rotation,

            "torso_rotation": torso_rotation
        }

    def apply(
        self,
        direction,
        dt,
        base_head,
        base_torso,
        **kwargs
    ):

        import bpy

        result = self.evaluate(
            direction,
            dt,
            base_head,
            base_torso,
            **kwargs
        )

        self.head.rotation_euler = (
            result["head_rotation"]
        )

        self.torso.rotation_euler = (
            result["torso_rotation"]
        )

        bpy.context.view_layer.update()

        return result

    def reset(self):

        self.engine.reset()

    def statistics(self):

        return {
            **self.engine.statistics(),

            "head_limits": self.HEAD_LIMITS,

            "torso_limits": self.TORSO_LIMITS,

            "additive_orientation": True,

            "baseline_preservation": True
        }
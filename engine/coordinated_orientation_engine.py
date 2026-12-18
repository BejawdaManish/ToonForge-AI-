import math

from orientation_overlay_engine import (
    OrientationOverlayEngine
)

from quaternion_composition_engine import (
    QuaternionCompositionEngine
)


class CoordinatedOrientationEngine(OrientationOverlayEngine):

    def evaluate(
        self,
        direction,
        dt,
        base_head,
        base_torso,
        idle_rotation=(0.0, 0.0, 0.0),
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

        torso_limits = tuple(
            math.radians(value)
            for value in self.TORSO_LIMITS
        )

        composition = QuaternionCompositionEngine.compose(
            base=base_torso,
            primary=orientation["torso_rotation"],
            secondary=idle_rotation,
            limits=torso_limits
        )

        torso_rotation = composition["rotation"]

        return {
            **orientation,

            "head_rotation": head_rotation,

            "torso_rotation": torso_rotation,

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

            "orientation_offset":
                composition["primary_offset"],

            "idle_offset":
                composition["secondary_offset"],

            "requested_idle_offset":
                composition["requested_secondary_offset"],

            "clamped_axes":
                composition["clamped_axes"],

            "quaternion_norm":
                composition["quaternion_norm"],

            "coordinated_rotation": True
        }

    def statistics(self):

        return {
            **super().statistics(),

            "coordinated_orientation": True,

            "quaternion_assisted_composition": True,

            "idle_priority_within_limits": True,

            "bounded_rotation_composition": True
        }


if __name__ == "__main__":

    assert issubclass(
        CoordinatedOrientationEngine,
        OrientationOverlayEngine
    )

    result = QuaternionCompositionEngine.compose(
        base=tuple(map(math.radians, (0, 0, 20))),
        primary=tuple(map(math.radians, (0, 0, 10))),
        secondary=tuple(map(math.radians, (0, 0, 0.3))),
        limits=tuple(map(math.radians, (10, 10, 25)))
    )

    assert abs(
        math.degrees(result["rotation"][2]) - 25
    ) <= 0.0001

    assert abs(
        math.degrees(result["secondary_offset"][2]) - 0.3
    ) <= 0.0001

    print("=" * 60)
    print("COORDINATED ORIENTATION DIAGNOSTIC")
    print("=" * 60)

    print("BASE ENGINE COMPATIBILITY: PASSED")
    print("ROTATION COMPOSITION: PASSED")
    print("IDLE RESERVATION: PASSED")
    print("QUATERNION NORM:", result["quaternion_norm"])
    print("CLAMPED AXES:", result["clamped_axes"])
    print("FAILED: 0")
    print("TOONFORGE COORDINATED ORIENTATION SUCCESS")
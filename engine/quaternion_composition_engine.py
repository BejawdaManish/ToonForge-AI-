import math

from mathutils import Euler

from rotation_composition_engine import (
    RotationCompositionEngine
)


class QuaternionCompositionEngine:

    @staticmethod
    def compose(base, primary, secondary, limits):

        vectors = (base, primary, secondary, limits)

        if any(len(vector) != 3 for vector in vectors):
            raise ValueError("Expected three rotation axes")

        if not all(
            math.isfinite(value)
            for vector in vectors
            for value in vector
        ):
            raise ValueError("Invalid rotation values")

        base_euler = Euler(tuple(base), "XYZ")

        base_quaternion = base_euler.to_quaternion()

        secondary_quaternion = Euler(
            tuple(secondary), "XYZ"
        ).to_quaternion()

        combined_quaternion = (
            base_quaternion @ secondary_quaternion
        )

        combined_euler = combined_quaternion.to_euler(
            "XYZ", base_euler
        )

        secondary_offset = tuple(
            actual - original
            for actual, original in zip(
                combined_euler, base_euler
            )
        )

        result = RotationCompositionEngine.compose(
            base,
            primary,
            secondary_offset,
            limits
        )

        final_quaternion = Euler(
            result["rotation"], "XYZ"
        ).to_quaternion()

        return {
            **result,

            "requested_secondary_offset":
                secondary_offset,

            "quaternion": tuple(final_quaternion),

            "quaternion_norm": final_quaternion.magnitude
        }


if __name__ == "__main__":

    radians = math.radians

    base = tuple(map(radians, (5, 3, 20)))

    primary = tuple(map(radians, (2, 1, 10)))

    secondary = tuple(map(radians, (0.6, 0.4, 0.3)))

    limits = tuple(map(radians, (10, 10, 25)))

    result = QuaternionCompositionEngine.compose(
        base, primary, secondary, limits
    )

    print("=" * 60)
    print("QUATERNION COMPOSITION DIAGNOSTIC")
    print("=" * 60)

    for key in (
        "rotation",
        "primary_offset",
        "secondary_offset"
    ):

        print(
            key.upper(),
            tuple(
                round(math.degrees(v), 6)
                for v in result[key]
            )
        )

    assert abs(
        result["quaternion_norm"] - 1.0
    ) <= 0.000001

    for value, limit in zip(
        result["rotation"], limits
    ):

        assert abs(value) <= limit + 0.000001

    for actual, expected in zip(
        result["secondary_offset"],
        result["requested_secondary_offset"]
    ):

        assert abs(actual - expected) <= 0.000001

    print("QUATERNION NORM:", result["quaternion_norm"])
    print("CLAMPED AXES:", result["clamped_axes"])
    print("SECONDARY PRESERVATION: PASSED")
    print("ROTATION LIMITS: PASSED")
    print("FAILED: 0")
    print("TOONFORGE QUATERNION COMPOSITION SUCCESS")

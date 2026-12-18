import math


class RotationCompositionEngine:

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

        if any(limit <= 0 for limit in limits):
            raise ValueError("Invalid rotation limits")

        rotation = []
        applied_primary = []
        applied_secondary = []
        clamped_axes = 0

        for original, main, idle, limit in zip(
            base, primary, secondary, limits
        ):

            lower = min(-limit, original)
            upper = max(limit, original)

            # Reserve available space for secondary motion.

            safe_idle = max(
                lower - original,
                min(upper - original, idle)
            )

            primary_lower = lower - original - safe_idle
            primary_upper = upper - original - safe_idle

            safe_main = max(
                primary_lower,
                min(primary_upper, main)
            )

            combined = original + safe_main + safe_idle

            if (
                abs(safe_main - main) > 1e-9
                or abs(safe_idle - idle) > 1e-9
            ):
                clamped_axes += 1

            rotation.append(combined)
            applied_primary.append(safe_main)
            applied_secondary.append(safe_idle)

        return {
            "rotation": tuple(rotation),
            "primary_offset": tuple(applied_primary),
            "secondary_offset": tuple(applied_secondary),
            "clamped_axes": clamped_axes
        }


if __name__ == "__main__":

    engine = RotationCompositionEngine()

    radians = math.radians

    result = engine.compose(
        base=(0.0, 0.0, radians(20)),
        primary=(0.0, 0.0, radians(10)),
        secondary=(0.0, 0.0, radians(0.3)),
        limits=(
            radians(10),
            radians(10),
            radians(25)
        )
    )

    print("=" * 60)
    print("ROTATION COMPOSITION DIAGNOSTIC")
    print("=" * 60)

    for key in (
        "rotation",
        "primary_offset",
        "secondary_offset"
    ):

        print(
            key.upper(),
            tuple(
                round(math.degrees(value), 6)
                for value in result[key]
            )
        )

    assert abs(
        result["rotation"][2] - radians(25)
    ) <= 1e-8

    assert abs(
        result["secondary_offset"][2] - radians(0.3)
    ) <= 1e-8

    assert abs(
        result["primary_offset"][2] - radians(4.7)
    ) <= 1e-8

    print("CLAMPED_AXES:", result["clamped_axes"])
    print("FAILED: 0")
    print("TOONFORGE ROTATION COMPOSITION SUCCESS")
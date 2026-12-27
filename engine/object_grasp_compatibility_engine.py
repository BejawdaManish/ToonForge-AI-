import math


class ObjectGraspCompatibilityEngine:

    PROFILE_VERSION = 1

    MINIMUM_GRIP_RATIO = .08
    MAXIMUM_GRIP_RATIO = .85
    MAXIMUM_LENGTH_RATIO = 3.0

    @classmethod
    def evaluate(cls, palm_dimensions, object_dimensions):

        palm = tuple(float(v) for v in palm_dimensions)
        dimensions = tuple(
            float(v) for v in object_dimensions
        )

        for values in (palm, dimensions):

            if len(values) != 3 or not all(
                math.isfinite(v) and v > 0
                for v in values
            ):
                raise ValueError("Invalid dimensions")

        palm_width = palm[0]
        palm_length = palm[2]

        thickness, width, length = sorted(dimensions)

        grip_ratio = width / palm_width
        length_ratio = length / palm_length

        reasons = []

        if grip_ratio < cls.MINIMUM_GRIP_RATIO:

            reasons.append("object_too_thin")

        if grip_ratio > cls.MAXIMUM_GRIP_RATIO:

            reasons.append("object_too_wide")

        if length_ratio > cls.MAXIMUM_LENGTH_RATIO:

            reasons.append("object_too_long")

        compatible = not reasons

        grasp_type = None

        if compatible:

            if grip_ratio <= .30:

                grasp_type = "precision"

            elif grip_ratio <= .60:

                grasp_type = "cylindrical"

            else:

                grasp_type = "wide"

        return {
            "profile_version": cls.PROFILE_VERSION,
            "compatible": compatible,
            "grasp_type": grasp_type,
            "palm_width": palm_width,
            "palm_length": palm_length,
            "object_thickness": thickness,
            "object_grip_width": width,
            "object_length": length,
            "grip_ratio": grip_ratio,
            "length_ratio": length_ratio,
            "reasons": reasons,
            "geometry_modified": False
        }

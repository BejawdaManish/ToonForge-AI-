import math


class AdaptiveFingerGraspEngine:

    PROFILE_VERSION = 1

    PROFILES = {

        "precision": {
            "Index": (35, 45, 20),
            "Middle": (25, 35, 15),
            "Ring": (40, 50, 25),
            "Pinky": (45, 55, 30),
            "Thumb": (25, 30)
        },

        "cylindrical": {
            "Index": (45, 55, 30),
            "Middle": (50, 60, 35),
            "Ring": (55, 65, 40),
            "Pinky": (60, 65, 45),
            "Thumb": (25, 35)
        },

        "wide": {
            "Index": (20, 30, 15),
            "Middle": (25, 35, 20),
            "Ring": (30, 40, 25),
            "Pinky": (35, 45, 30),
            "Thumb": (15, 20)
        }
    }

    LIMITS = {
        "Index": (75, 75, 50),
        "Middle": (75, 75, 50),
        "Ring": (75, 75, 50),
        "Pinky": (75, 75, 50),
        "Thumb": (35, 45)
    }

    @classmethod
    def generate(cls, compatibility, strength=1.0):

        if not compatibility["compatible"]:

            raise ValueError(
                "Object is incompatible with hand"
            )

        grasp_type = compatibility["grasp_type"]

        if grasp_type not in cls.PROFILES:

            raise ValueError("Unsupported grasp type")

        if (
            isinstance(strength, bool)
            or not math.isfinite(strength)
            or not 0.0 <= strength <= 1.0
        ):

            raise ValueError("Invalid grasp strength")

        ratio = float(
            compatibility["grip_ratio"]
        )

        if not math.isfinite(ratio) or ratio <= 0:

            raise ValueError("Invalid grip ratio")

        # Smaller objects require tighter curvature.
        size_factor = max(
            .65,
            min(1.25, 1.20 - ratio * .55)
        )

        angles = {}

        for finger, profile in (
            cls.PROFILES[grasp_type].items()
        ):

            angles[finger] = tuple(
                min(
                    cls.LIMITS[finger][index],
                    angle * size_factor * strength
                )
                for index, angle in enumerate(profile)
            )

        radians = {
            finger: tuple(
                math.radians(angle)
                for angle in values
            )
            for finger, values in angles.items()
        }

        return {
            "profile_version": cls.PROFILE_VERSION,
            "grasp_type": grasp_type,
            "grip_ratio": ratio,
            "strength": strength,
            "size_factor": size_factor,
            "angles_degrees": angles,
            "angles_radians": radians,
            "finger_count": len(angles),
            "joint_count": sum(
                len(values)
                for values in angles.values()
            ),
            "geometry_modified": False
        }

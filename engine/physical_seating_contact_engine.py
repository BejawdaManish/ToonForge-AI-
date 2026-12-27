import math

from anatomical_sitting_pose_engine import (
    AnatomicalSittingPoseEngine
)


class PhysicalSeatingContactEngine:

    PROFILE_VERSION = 1
    CONTACT_CLEARANCE = .002
    PREFERRED_HEIGHT_RATIO = .99

    @classmethod
    def plan(
        cls,
        proportions,
        hip_to_waist_bottom,
        ground_height
    ):

        if (
            not math.isfinite(hip_to_waist_bottom)
            or hip_to_waist_bottom <= 0
        ):

            raise ValueError(
                "Invalid waist contact offset"
            )

        if not math.isfinite(ground_height):

            raise ValueError(
                "Invalid ground height"
            )

        hip_height = (
            proportions["preferred_seat_height"]
            * cls.PREFERRED_HEIGHT_RATIO
        )

        contact_offset = (
            hip_to_waist_bottom
            + cls.CONTACT_CLEARANCE
        )

        seat_height = hip_height - contact_offset

        if seat_height <= 0:

            raise ValueError(
                "Invalid physical seat height"
            )

        pose = AnatomicalSittingPoseEngine.plan(
            proportions,
            seat_height,
            hip_seat_offset=contact_offset
        )

        if not pose["reachable"]:

            raise RuntimeError(
                "Physical sitting pose unreachable"
            )

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actor": proportions["actor"],
            "ground_height": ground_height,
            "seat_height": seat_height,
            "world_seat_height": (
                ground_height + seat_height
            ),
            "world_hip_height": (
                ground_height + hip_height
            ),
            "hip_to_waist_bottom": hip_to_waist_bottom,
            "contact_clearance": cls.CONTACT_CLEARANCE,
            "required_seat_width": (
                proportions["waist_width"] + .10
            ),
            "required_seat_depth": (
                proportions["waist_depth"] + .04
            ),
            "pose": pose,
            "geometry_modified": False
        }

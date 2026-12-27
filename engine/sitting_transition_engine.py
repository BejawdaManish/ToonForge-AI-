import math


class SittingTransitionEngine:

    PROFILE_VERSION = 1
    TOLERANCE = 1e-6
    MAXIMUM_KNEE_ANGLE = 135.0

    @staticmethod
    def smoothstep(value):

        return value ** 3 * (
            value * (value * 6 - 15) + 10
        )

    @classmethod
    def solve_leg(
        cls,
        hip,
        ankle,
        upper,
        lower
    ):

        dx = ankle[0] - hip[0]
        dz = ankle[1] - hip[1]

        distance = math.hypot(dx, dz)

        if (
            distance <= cls.TOLERANCE
            or distance > upper + lower + cls.TOLERANCE
            or distance < abs(upper - lower)
        ):

            raise ValueError(
                "Unreachable transition pose"
            )

        ux = dx / distance
        uz = dz / distance

        along = (
            upper ** 2
            - lower ** 2
            + distance ** 2
        ) / (2 * distance)

        bend = math.sqrt(
            max(0.0, upper ** 2 - along ** 2)
        )

        knee = (
            hip[0] + ux * along - uz * bend,
            hip[1] + uz * along + ux * bend
        )

        cosine = (
            distance ** 2
            - upper ** 2
            - lower ** 2
        ) / (2 * upper * lower)

        angle = math.degrees(
            math.acos(
                max(-1.0, min(1.0, cosine))
            )
        )

        if angle > cls.MAXIMUM_KNEE_ANGLE:

            raise ValueError(
                "Knee angle exceeds limit"
            )

        return {
            "hip": tuple(hip),
            "knee": knee,
            "ankle": tuple(ankle),
            "knee_angle": angle,
            "upper_length_error": abs(
                math.dist(hip, knee) - upper
            ),
            "lower_length_error": abs(
                math.dist(knee, ankle) - lower
            )
        }

    @classmethod
    def generate(
        cls,
        sitting_pose,
        duration=1.5,
        fps=30,
        direction="sit"
    ):

        if not sitting_pose["reachable"]:

            raise ValueError(
                "Invalid sitting pose"
            )

        if direction not in ("sit", "stand"):

            raise ValueError(
                "Invalid transition direction"
            )

        if (
            not math.isfinite(duration)
            or duration <= 0
            or type(fps) is not int
            or fps <= 0
        ):

            raise ValueError(
                "Invalid timing"
            )

        intervals = max(
            2, round(duration * fps)
        )

        frames = []

        for index in range(intervals + 1):

            progress = index / intervals

            if direction == "stand":
                progress = 1.0 - progress

            weight = cls.smoothstep(progress)

            legs = {}

            for side, leg in sitting_pose["legs"].items():

                upper = leg["thigh_length"]
                lower = leg["shin_length"]

                ankle = tuple(leg["ankle"])

                seated_hip = tuple(leg["hip"])

                standing_hip = (
                    ankle[0],
                    ankle[1] + upper + lower
                )

                hip = tuple(
                    start + (end - start) * weight
                    for start, end in zip(
                        standing_hip,
                        seated_hip
                    )
                )

                legs[side] = cls.solve_leg(
                    hip,
                    ankle,
                    upper,
                    lower
                )

            frames.append({
                "frame": index,
                "time": index / fps,
                "progress": progress,
                "blend": weight,
                "legs": legs
            })

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actor": sitting_pose["actor"],
            "direction": direction,
            "fps": fps,
            "frames": frames,
            "frame_count": len(frames),
            "duration": intervals / fps,
            "fixed_foot_targets": True,
            "geometry_modified": False
        }

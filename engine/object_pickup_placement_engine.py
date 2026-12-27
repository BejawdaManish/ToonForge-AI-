import math


class ObjectPickupPlacementEngine:

    PROFILE_VERSION = 1

    PHASES = (
        ("idle", .30),
        ("reach", .80),
        ("grasp", .35),
        ("lift", .65),
        ("hold", .50),
        ("place", .80),
        ("release", .35),
        ("return", .80)
    )

    @staticmethod
    def smoothstep(value):

        return (
            value ** 3
            * (value * (value * 6 - 15) + 10)
        )

    @staticmethod
    def position(value):

        result = tuple(float(v) for v in value)

        if len(result) != 3 or not all(
            math.isfinite(v) for v in result
        ):

            raise ValueError("Invalid position")

        return result

    @staticmethod
    def interpolate(first, second, blend):

        return tuple(
            a + (b - a) * blend
            for a, b in zip(first, second)
        )

    @classmethod
    def generate(
        cls,
        rest_position,
        pickup_position,
        placement_position,
        lift_height=.25,
        fps=30
    ):

        rest = cls.position(rest_position)
        pickup = cls.position(pickup_position)
        placement = cls.position(placement_position)

        if (
            isinstance(fps, bool)
            or not isinstance(fps, int)
            or fps < 1
        ):

            raise ValueError("Invalid FPS")

        if (
            not math.isfinite(lift_height)
            or lift_height <= 0
        ):

            raise ValueError("Invalid lift height")

        lifted = (
            pickup[0],
            pickup[1],
            max(pickup[2], placement[2])
            + lift_height
        )

        definitions = {
            "idle": (rest, rest, 0, 0, False),
            "reach": (rest, pickup, 0, 0, False),
            "grasp": (pickup, pickup, 0, 1, False),
            "lift": (pickup, lifted, 1, 1, True),
            "hold": (lifted, lifted, 1, 1, True),
            "place": (lifted, placement, 1, 1, True),
            "release": (placement, placement, 1, 0, False),
            "return": (placement, rest, 0, 0, False)
        }

        frames = []
        segments = []

        for phase, duration in cls.PHASES:

            first, second, g0, g1, attached = (
                definitions[phase]
            )

            intervals = max(
                2,
                round(duration * fps)
            )

            start = len(frames) + 1

            for index in range(intervals + 1):

                if frames and index == 0:
                    continue

                progress = index / intervals

                blend = cls.smoothstep(progress)

                hand_position = cls.interpolate(
                    first,
                    second,
                    blend
                )

                strength = g0 + (g1 - g0) * blend

                frames.append({
                    "frame": len(frames) + 1,
                    "phase": phase,
                    "progress": progress,
                    "hand_position": hand_position,
                    "grasp_strength": strength,
                    "attached": attached
                })

            segments.append({
                "phase": phase,
                "start_frame": start,
                "end_frame": len(frames)
            })

        return {
            "profile_version": cls.PROFILE_VERSION,
            "fps": fps,
            "total_frames": len(frames),
            "duration": (len(frames) - 1) / fps,
            "rest_position": rest,
            "pickup_position": pickup,
            "placement_position": placement,
            "lifted_position": lifted,
            "segments": segments,
            "frames": frames,
            "geometry_modified": False
        }

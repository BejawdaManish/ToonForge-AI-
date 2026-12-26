import math


class ProceduralHandGestureEngine:

    JOINTS = (
        "shoulder",
        "elbow",
        "wrist"
    )

    SIDES = ("Left", "Right")

    LIMITS = {
        "shoulder": 1.40,
        "elbow": 2.10,
        "wrist": 0.70
    }

    # Joint offsets in degrees.
    # Values represent procedural pose targets,
    # not absolute Blender joint rotations.

    # shoulder, elbow, wrist, frequency, amplitude

    GESTURES = {

        "wave": (
            (-15, 55, 0),
            (-75, 15, 0),
            (0, 10, 0),
            2.5, 18
        ),

        "goodbye_wave": (
            (-10, 48, 0),
            (-65, 12, 0),
            (0, 8, 0),
            1.8, 15
        ),

        "open_palms": (
            (-25, 25, 5),
            (-50, 15, 0),
            (5, -15, 8),
            0.8, 5
        ),

        "explaining": (
            (-30, 20, 5),
            (-55, 10, 0),
            (5, 8, 0),
            1.5, 12
        ),

        "pointing": (
            (-55, 35, 0),
            (-15, 5, 0),
            (0, 0, 0),
            0.5, 3
        ),

        "affirmative": (
            (-25, 15, 0),
            (-65, 10, 0),
            (5, 0, 0),
            1.8, 8
        ),

        "defensive": (
            (-35, 30, 0),
            (-70, 10, 0),
            (-15, 5, 0),
            0.7, 4
        ),

        "shrug": (
            (-15, 40, 0),
            (-65, 20, 0),
            (5, -15, 0),
            0.8, 6
        ),

        "celebration": (
            (-40, 65, 0),
            (-75, 10, 0),
            (5, 5, 0),
            2.0, 12
        ),

        "raised_hands": (
            (-30, 55, 0),
            (-85, 15, 0),
            (-10, 5, 0),
            1.0, 5
        ),

        "emphatic": (
            (-40, 25, 0),
            (-45, 10, 0),
            (0, 5, 0),
            2.2, 14
        ),

        "apologetic": (
            (-10, -8, 0),
            (-30, -5, 0),
            (0, -5, 0),
            0.5, 3
        ),

        "appreciation": (
            (-20, -5, 0),
            (-55, -10, 0),
            (0, -8, 0),
            0.7, 5
        ),

        "relaxed": (
            (-3, 3, 0),
            (-5, 2, 0),
            (0, 2, 0),
            0.5, 2
        ),

        "conversational": (
            (-18, 15, 0),
            (-35, 8, 0),
            (3, 5, 0),
            1.2, 8
        )
    }

    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        return p ** 3 * (
            p * (6 * p - 15) + 10
        )

    @classmethod
    def envelope(cls, t, duration):

        if t <= 0 or t >= duration:
            return 0.0

        fade = duration * 0.25

        if t < fade:
            return cls.smooth(t / fade)

        remaining = duration - t

        if remaining < fade:
            return cls.smooth(
                remaining / fade
            )

        return 1.0

    @classmethod
    def evaluate(
        cls,
        gesture,
        t,
        duration=1.5,
        strength=1.0,
        motion_speed=1.0,
        phase_time=None
    ):

        if gesture not in cls.GESTURES:
            raise ValueError(
                "Unsupported gesture"
            )

        if not all(
            math.isfinite(v)
            for v in (t, duration, strength)
        ):
            raise ValueError(
                "Non-finite motion input"
            )

        if t < 0 or duration <= 0:
            raise ValueError(
                "Invalid motion timing"
            )

        strength = max(
            0.0,
            min(1.0, strength)
        )

        if (
            isinstance(motion_speed, bool)
            or not math.isfinite(motion_speed)
            or not 0.5 <= motion_speed <= 1.5
        ):
            raise ValueError("Invalid gesture motion speed")

        shoulder, elbow, wrist, frequency, amplitude = (
            cls.GESTURES[gesture]
        )

        envelope = cls.envelope(
            t,
            duration
        )

        gain = envelope * strength

        if phase_time is None:
            phase_time = t * motion_speed

        if not math.isfinite(phase_time) or phase_time < 0:
            raise ValueError("Invalid gesture phase time")

        oscillation = math.sin(
            2 * math.pi * frequency * phase_time
        ) * amplitude

        result = {}

        for side in cls.SIDES:

            sign = -1.0 if side == "Left" else 1.0

            poses = {
                "shoulder": (
                    shoulder[0],
                    shoulder[1],
                    shoulder[2]
                ),

                "elbow": (
                    elbow[0],
                    elbow[1],
                    elbow[2]
                ),

                "wrist": (
                    wrist[0],
                    wrist[1],
                    wrist[2]
                )
            }

            if gesture in (
                "wave",
                "goodbye_wave"
            ):

                poses["wrist"] = (
                    wrist[0],
                    wrist[1] + oscillation,
                    wrist[2]
                )

            else:

                poses["elbow"] = (
                    elbow[0] + oscillation,
                    elbow[1],
                    elbow[2]
                )

            for joint in cls.JOINTS:

                x, y, z = poses[joint]

                mirrored = (
                    x,
                    y * sign,
                    z * sign
                )

                limit = cls.LIMITS[joint]

                rotation = tuple(
                    max(
                        -limit,
                        min(
                            limit,
                            math.radians(v) * gain
                        )
                    )
                    for v in mirrored
                )

                result[f"{side}_{joint}"] = rotation

        return result

    @classmethod
    def statistics(cls):

        return {
            "supported_gestures":
                len(cls.GESTURES),

            "controlled_joints": 6,

            "rotation_channels": 18,

            "smooth_entry": True,

            "smooth_exit": True,

            "mirrored_pose_support": True,

            "external_api_required": False
        }

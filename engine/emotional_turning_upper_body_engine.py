import math

from emotion_movement_profile_engine import EmotionMovementProfile


class EmotionalTurningUpperBodyEngine:

    HEAD_MULTIPLIERS = {
        "neutral": 1.00,
        "talking": 1.00,
        "happy": 1.15,
        "sad": 0.65,
        "angry": 1.10,
        "confused": 0.80,
        "surprised": 1.25
    }

    def __init__(self, duration, frame_profiles, fps):

        if isinstance(duration, bool) or isinstance(fps, bool):
            raise ValueError("Invalid timing")

        self.duration = float(duration)
        self.fps = float(fps)

        if (
            not math.isfinite(self.duration)
            or self.duration <= 0.0
            or not math.isfinite(self.fps)
            or self.fps <= 0.0
        ):
            raise ValueError("Invalid timing")

        frames = sorted(frame_profiles)

        if len(frames) < 2:
            raise ValueError("Insufficient upper body samples")

        if any(type(frame) is not int for frame in frames):
            raise ValueError("Invalid frame number")

        if frames != list(range(frames[0], frames[-1] + 1)):
            raise ValueError("Non-contiguous upper body samples")

        self.intervals = len(frames) - 1

        if abs(self.intervals / self.fps - self.duration) > 1e-8:
            raise ValueError("Upper body duration mismatch")

        self.samples = []

        for frame in frames:

            profile = frame_profiles[frame]

            torso = self.validate_multiplier(
                profile["torso_multiplier"]
            )

            head = self.validate_multiplier(
                profile["head_multiplier"]
            )

            self.samples.append((torso, head))

    @staticmethod
    def validate_multiplier(value):

        if isinstance(value, bool):
            raise ValueError("Invalid multiplier")

        value = float(value)

        if not math.isfinite(value) or not 0.5 <= value <= 1.5:
            raise ValueError("Invalid multiplier")

        return value

    @classmethod
    def profile(cls, emotion="neutral", strength=1.0):

        data = EmotionMovementProfile.evaluate(
            emotion,
            strength
        )

        head = cls.HEAD_MULTIPLIERS[data["emotion"]]

        return {
            "torso_multiplier":
                data["torso_motion_multiplier"],

            "head_multiplier":
                1.0 + (head - 1.0) * data["strength"]
        }

    def evaluate(self, elapsed):

        if isinstance(elapsed, bool):
            raise ValueError("Invalid elapsed time")

        elapsed = float(elapsed)

        if not math.isfinite(elapsed):
            raise ValueError("Invalid elapsed time")

        t = max(0.0, min(self.duration, elapsed))

        if t == self.duration:

            torso, head = self.samples[-1]

        else:

            scaled = t / self.duration * self.intervals

            index = min(
                int(scaled),
                self.intervals - 1
            )

            u = scaled - index

            weight = (
                u ** 3
                * (10.0 - 15.0 * u + 6.0 * u ** 2)
            )

            first = self.samples[index]
            second = self.samples[index + 1]

            torso = first[0] + (
                second[0] - first[0]
            ) * weight

            head = first[1] + (
                second[1] - first[1]
            ) * weight

        return {
            "torso_multiplier": torso,
            "head_multiplier": head,
            "elapsed": t
        }

    def statistics(self):

        return {
            "duration": self.duration,
            "fps": self.fps,
            "samples": len(self.samples),
            "supported_emotions": len(self.HEAD_MULTIPLIERS),
            "deterministic_access": True,
            "smooth_interpolation": True,
            "blender_independent": True
        }

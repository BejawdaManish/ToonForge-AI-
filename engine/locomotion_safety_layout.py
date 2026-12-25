
import math


class LocomotionSafetyLayout:

    def __init__(self, safety_gap=0.25):

        self.safety_gap = float(safety_gap)

        if not math.isfinite(self.safety_gap):
            raise ValueError("Invalid safety gap")

        if self.safety_gap < 0:
            raise ValueError("Negative safety gap")

    def required_offset(self, left_frames, right_frames):

        if not left_frames:
            raise ValueError("Missing animation bounds")

        if set(left_frames) != set(right_frames):
            raise ValueError("Frame mismatch")

        required = 0.0
        minimum_gap = float("inf")
        closest_frame = None

        for frame in sorted(left_frames):

            left = left_frames[frame]
            right = right_frames[frame]

            for bounds in (left, right):

                minimum = float(bounds["minimum_x"])
                maximum = float(bounds["maximum_x"])

                if not all(
                    math.isfinite(v)
                    for v in (minimum, maximum)
                ):
                    raise ValueError("Invalid bounds")

                if maximum < minimum:
                    raise ValueError("Reversed bounds")

            gap = (
                float(right["minimum_x"])
                - float(left["maximum_x"])
            )

            if gap < minimum_gap:
                minimum_gap = gap
                closest_frame = frame

            required = max(
                required,
                self.safety_gap - gap
            )

        return {
            "required_offset": required,
            "minimum_original_gap": minimum_gap,
            "closest_frame": closest_frame,
            "predicted_corrected_gap":
                minimum_gap + required,
            "safety_gap": self.safety_gap,
            "frame_checks": len(left_frames)
        }

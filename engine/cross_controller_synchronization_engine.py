import math


class CrossControllerSynchronizationEngine:

    LIMITS = {
        "shoulder": math.radians(3.0),
        "elbow": math.radians(3.5),
        "wrist": math.radians(4.0),
        "torso": math.radians(2.0)
    }

    GROUP_BUDGET = math.radians(9.0)

    @classmethod
    def refine(cls, original_tracks, refined_tracks):

        if not original_tracks:
            raise ValueError("Empty controller tracks")

        if set(original_tracks) != set(refined_tracks):
            raise ValueError("Controller mismatch")

        lengths = {
            len(track)
            for tracks in (original_tracks, refined_tracks)
            for track in tracks.values()
        }

        if len(lengths) != 1 or min(lengths) == 0:
            raise ValueError("Invalid track lengths")

        frames = lengths.pop()

        result = {
            name: []
            for name in original_tracks
        }

        for frame in range(frames):

            corrections = {}

            for name in original_tracks:

                original = original_tracks[name][frame]
                refined = refined_tracks[name][frame]

                if len(original) != 3 or len(refined) != 3:
                    raise ValueError("Invalid rotation dimensions")

                if not all(
                    math.isfinite(v)
                    for v in (*original, *refined)
                ):
                    raise ValueError("Invalid rotation")

                joint = next(
                    (
                        key for key in cls.LIMITS
                        if key in name.lower()
                    ),
                    None
                )

                limit = cls.LIMITS.get(joint, 0.0)

                delta = tuple(
                    b - a
                    for a, b in zip(original, refined)
                )

                magnitude = math.sqrt(
                    sum(v * v for v in delta)
                )

                scale = (
                    min(1.0, limit / magnitude)
                    if magnitude > 0.0
                    else 1.0
                )

                corrections[name] = tuple(
                    v * scale for v in delta
                )

            combined = math.sqrt(
                sum(
                    value ** 2
                    for correction in corrections.values()
                    for value in correction
                )
            )

            shared_scale = (
                min(1.0, cls.GROUP_BUDGET / combined)
                if combined > 0.0
                else 1.0
            )

            if frame in (0, frames - 1):
                shared_scale = 0.0

            for name in original_tracks:

                original = original_tracks[name][frame]

                result[name].append(
                    tuple(
                        a + b * shared_scale
                        for a, b in zip(
                            original,
                            corrections[name]
                        )
                    )
                )

        return result

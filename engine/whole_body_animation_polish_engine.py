import math


class WholeBodyAnimationPolishEngine:

    MIN_RETENTION = 0.65
    MAX_RETENTION = 1.0

    ACTIVITY_REFERENCE = math.radians(90.0)

    @classmethod
    def refine(
        cls,
        original_tracks,
        refined_tracks,
        fps,
        strength=1.0,
        enabled=True
    ):

        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid frame rate")

        if not math.isfinite(strength):
            raise ValueError("Invalid polish strength")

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

        for tracks in (original_tracks, refined_tracks):

            for track in tracks.values():

                for rotation in track:

                    if len(rotation) != 3:
                        raise ValueError("Invalid rotation")

                    if not all(
                        math.isfinite(v)
                        for v in rotation
                    ):
                        raise ValueError("Non-finite rotation")

        strength = max(0.0, min(1.0, strength))

        result = {
            name: [tuple(v) for v in track]
            for name, track in refined_tracks.items()
        }

        if not enabled or strength == 0.0 or frames < 3:
            return result

        for frame in range(1, frames - 1):

            velocities = []

            for track in original_tracks.values():

                velocity = math.sqrt(
                    sum(
                        ((b - a) * fps / 2.0) ** 2
                        for a, b in zip(
                            track[frame - 1],
                            track[frame + 1]
                        )
                    )
                )

                velocities.append(velocity)

            activity = math.sqrt(
                sum(v * v for v in velocities)
                / len(velocities)
            )

            normalized = min(
                1.0,
                activity / cls.ACTIVITY_REFERENCE
            )

            activity_weight = (
                normalized ** 2
                * (3.0 - 2.0 * normalized)
            )

            edge_distance = min(
                frame,
                frames - 1 - frame
            )

            edge = min(
                1.0,
                edge_distance / max(1.0, fps * 0.15)
            )

            edge = edge ** 2 * (3.0 - 2.0 * edge)

            retention = (
                cls.MAX_RETENTION
                - (cls.MAX_RETENTION - cls.MIN_RETENTION)
                * activity_weight
                * strength
                * edge
            )

            for name in original_tracks:

                original = original_tracks[name][frame]
                refined = refined_tracks[name][frame]

                result[name][frame] = tuple(
                    a + (b - a) * retention
                    for a, b in zip(original, refined)
                )

        return result

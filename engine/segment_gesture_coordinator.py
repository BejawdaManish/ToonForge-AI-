import math

from personality_gesture_coordinator import (
    PersonalityGestureCoordinator
)


class SegmentGestureCoordinator:

    def __init__(self, character_id):

        self.character_id = character_id

        self.legacy = PersonalityGestureCoordinator(
            character_id,
            personality_movement=False
        )

        self.personalized = None

    def resolve(self, segment):

        enabled = segment.get(
            "personality_movement", False
        )

        if type(enabled) is not bool:

            raise ValueError(
                "Invalid personality movement flag"
            )

        if not enabled:
            return self.legacy

        if self.personalized is None:

            self.personalized = (
                PersonalityGestureCoordinator(
                    self.character_id,
                    personality_movement=True
                )
            )

        return self.personalized

    def smooth_weights(self, weights, segments, fps):

        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid frame rate")

        if set(weights) != set(segments):
            raise ValueError("Frame mapping mismatch")

        if not weights:
            return {}

        frames = sorted(weights)

        if frames != list(range(frames[0], frames[-1] + 1)):
            raise ValueError("Non-contiguous animation frames")

        for value in weights.values():

            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Invalid transition weight")

        durations = {
            frame: self.resolve(
                segments[frame]
            ).transition_duration
            for frame in frames
        }

        result = dict(weights)

        def maximum_step(first, second):

            duration = max(
                durations[first],
                durations[second]
            )

            return 1.0 / (duration * fps)

        for previous, current in zip(
            frames, frames[1:]
        ):

            result[current] = min(
                result[current],
                result[previous]
                + maximum_step(previous, current)
            )

        for current, following in zip(
            reversed(frames[:-1]),
            reversed(frames[1:])
        ):

            result[current] = min(
                result[current],
                result[following]
                + maximum_step(current, following)
            )

        for frame in frames:

            value = result[frame]

            result[frame] = min(
                weights[frame],
                value,
                self.legacy.smooth(value)
            )

        return result

    def statistics(self, segment):

        return self.resolve(segment).statistics()

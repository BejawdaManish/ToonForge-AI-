from adaptive_mouth_transition_engine import (
    AdaptiveMouthTransitionEngine as Transition
)


class AdaptiveDialoguePoseEngine:

    PROFILE_VERSION = 1

    @classmethod
    def evaluate(cls, cues, speaker, time, get_shape):

        for index, cue in enumerate(cues):

            if cue["speaker"] != speaker:
                continue

            start = float(cue["start"])
            end = float(cue["end"])

            if not start <= time < end:
                continue

            shape = cue["value"]
            current = get_shape(shape)

            # Preserve silence and closed phonemes.
            if shape in ("X", "A"):
                return current

            duration = end - start

            if index > 0:

                previous = cues[index - 1]

                if (
                    previous["speaker"] == speaker
                    and previous["line_index"] == cue["line_index"]
                    and abs(previous["end"] - start) < 0.001
                ):

                    previous_shape = previous["value"]

                    transition = Transition.transition_duration(
                        previous_shape,
                        shape,
                        previous["end"] - previous["start"],
                        duration
                    )

                    if transition > 0 and time - start < transition:

                        progress = (time - start) / transition

                        if previous_shape not in ("X", "A"):
                            progress = 0.5 + 0.5 * progress

                        return Transition.evaluate(
                            get_shape(previous_shape),
                            current,
                            progress
                        )

            if index + 1 < len(cues):

                following = cues[index + 1]

                if (
                    following["speaker"] == speaker
                    and following["line_index"] == cue["line_index"]
                    and abs(following["start"] - end) < 0.001
                ):

                    following_shape = following["value"]

                    transition = Transition.transition_duration(
                        shape,
                        following_shape,
                        duration,
                        following["end"] - following["start"]
                    )

                    if transition > 0 and end - time < transition:

                        progress = 1.0 - (
                            (end - time) / transition
                        )

                        if following_shape not in ("X", "A"):
                            progress *= 0.5

                        return Transition.evaluate(
                            current,
                            get_shape(following_shape),
                            progress
                        )

            return current

        return get_shape("X")

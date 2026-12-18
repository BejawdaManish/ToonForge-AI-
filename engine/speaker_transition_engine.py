import math

from active_speaker_engine import ActiveSpeakerEngine


class SpeakerTransitionEngine:

    def __init__(self, speaker_engine, transition_duration=0.35):

        if not isinstance(speaker_engine, ActiveSpeakerEngine):
            raise TypeError("Invalid speaker engine")

        if not math.isfinite(transition_duration) or transition_duration <= 0:
            raise ValueError("Invalid transition duration")

        self.engine = speaker_engine
        self.transition_duration = transition_duration

        self.boundaries = sorted({
            0.0,
            *(
                value
                for line in self.engine.timeline
                for value in (line["start"], line["end"])
            )
        })

        self.transitions = []

        previous = None

        for boundary in self.boundaries:

            current = self.engine.evaluate(
                boundary
            )["active_speaker"]

            if current != previous:

                self.transitions.append({
                    "time": boundary,
                    "previous_speaker": previous,
                    "current_speaker": current
                })

                previous = current

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    def evaluate(self, time):

        state = self.engine.evaluate(time)

        time = state["time"]

        transition = next(
            (
                event
                for event in reversed(self.transitions)
                if event["time"] <= time
            ),
            None
        )

        if transition is None:

            return {
                **state,
                "previous_speaker": None,
                "current_speaker": None,
                "transition_active": False,
                "transition_progress": 1.0,
                "transition_weight": 1.0
            }

        elapsed = time - transition["time"]

        progress = min(
            1.0,
            elapsed / self.transition_duration
        )

        return {
            **state,

            "previous_speaker":
                transition["previous_speaker"],

            "current_speaker":
                transition["current_speaker"],

            "transition_active": progress < 1.0,

            "transition_progress": progress,

            "transition_weight": self.smoothstep(progress)
        }

    def statistics(self):

        return {
            "total_transitions": len(self.transitions),

            "transition_duration": self.transition_duration,

            "speaker_switches": sum(
                event["previous_speaker"] is not None
                and event["current_speaker"] is not None
                for event in self.transitions
            ),

            "conversation_starts": sum(
                event["previous_speaker"] is None
                for event in self.transitions
            ),

            "conversation_stops": sum(
                event["current_speaker"] is None
                for event in self.transitions
            )
        }

import math


class BodyLanguageTimelineEngine:

    def __init__(self, timeline, speaker):

        self.speaker = speaker
        self.timeline = []

        for index, line in enumerate(timeline):

            start = float(line["start"])
            end = float(line["end"])

            if not (
                math.isfinite(start)
                and math.isfinite(end)
                and 0 <= start < end
            ):
                raise ValueError(
                    f"Invalid dialogue interval: {index}"
                )

            dialogue = line.get("text") or line.get("dialogue")

            if not isinstance(dialogue, str) or not dialogue.strip():
                raise ValueError(
                    f"Missing dialogue text: line {index}"
                )

            self.timeline.append({
                "index": index,
                "speaker": line["speaker"],
                "dialogue": dialogue,
                "emotion": line.get("emotion", "neutral"),
                "start": start,
                "end": end,
                "duration": end - start
            })

        self.timeline.sort(
            key=lambda line: line["start"]
        )

    def select(self, t):

        if not math.isfinite(t) or t < 0:
            raise ValueError("Invalid animation time")

        active = [
            line
            for line in self.timeline
            if line["start"] <= t < line["end"]
        ]

        if not active:
            return None

        return next(
            (
                line for line in active
                if line["speaker"] == self.speaker
            ),
            active[0]
        )

    def evaluate(self, t):

        line = self.select(t)

        if line is None:

            return {
                "role": "idle",
                "dialogue": "",
                "emotion": "neutral",
                "local_time": 0.0,
                "duration": 0.0,
                "strength": 0.0,
                "line_index": None
            }

        role = (
            "speaker"
            if line["speaker"] == self.speaker
            else "listener"
        )

        return {
            "role": role,
            "dialogue": line["dialogue"],
            "emotion": line["emotion"],
            "local_time": t - line["start"],
            "duration": line["duration"],
            "strength": 1.0,
            "line_index": line["index"]
        }

    def statistics(self):

        return {
            "speaker": self.speaker,
            "total_segments": len(self.timeline),
            "speaker_segments": sum(
                line["speaker"] == self.speaker
                for line in self.timeline
            ),
            "listener_segments": sum(
                line["speaker"] != self.speaker
                for line in self.timeline
            )
        }

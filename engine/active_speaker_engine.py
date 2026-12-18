import math


class ActiveSpeakerEngine:

    def __init__(self, actor_ids, timeline):

        self.actor_ids = tuple(actor_ids)

        if len(self.actor_ids) < 2:
            raise ValueError("At least two actors required")

        if len(set(self.actor_ids)) != len(self.actor_ids):
            raise ValueError("Duplicate actor IDs")

        self.timeline = []

        for index, line in enumerate(timeline):

            speaker = line["speaker"]

            if speaker not in self.actor_ids:
                raise ValueError(f"Unknown speaker: {speaker}")

            start = float(line["start"])
            end = float(line["end"])

            if not (
                math.isfinite(start)
                and math.isfinite(end)
                and 0 <= start < end
            ):
                raise ValueError(f"Invalid interval: {index}")

            dialogue = line.get("text") or line.get("dialogue")

            if not isinstance(dialogue, str) or not dialogue.strip():
                raise ValueError(f"Missing dialogue: {index}")

            self.timeline.append({
                "index": index,
                "speaker": speaker,
                "start": start,
                "end": end,
                "duration": end - start,
                "dialogue": dialogue,
                "emotion": line.get("emotion", "neutral")
            })

        self.timeline.sort(
            key=lambda line: (line["start"], line["index"])
        )

    def evaluate(self, time):

        time = float(time)

        if not math.isfinite(time) or time < 0:
            raise ValueError("Invalid animation time")

        active = [
            line for line in self.timeline
            if line["start"] <= time < line["end"]
        ]

        primary = active[0] if active else None

        active_speakers = tuple(dict.fromkeys(
            line["speaker"] for line in active
        ))

        roles = {}

        for actor_id in self.actor_ids:

            if actor_id in active_speakers:
                role = "speaker"

            elif primary is not None:
                role = "listener"

            else:
                role = "idle"

            roles[actor_id] = role

        return {
            "time": time,

            "active_speaker": (
                primary["speaker"] if primary else None
            ),

            "active_speakers": active_speakers,

            "active_line": (
                dict(primary) if primary else None
            ),

            "active_lines": [
                dict(line) for line in active
            ],

            "roles": roles,

            "overlapping_dialogue": len(active) > 1,

            "simultaneous_speakers": len(active_speakers) > 1,

            "conversation_active": primary is not None
        }

    def evaluate_actor(self, actor_id, time):

        if actor_id not in self.actor_ids:
            raise ValueError(f"Unknown actor: {actor_id}")

        state = self.evaluate(time)

        role = state["roles"][actor_id]

        line = state["active_line"]

        if role == "speaker":

            line = next(
                item for item in state["active_lines"]
                if item["speaker"] == actor_id
            )

        return {
            "actor_id": actor_id,

            "role": role,

            "active_speaker": state["active_speaker"],

            "attention_target": (
                state["active_speaker"]
                if role == "listener"
                else None
            ),

            "dialogue": line["dialogue"] if line else "",

            "emotion": line["emotion"] if line else "neutral",

            "line_index": line["index"] if line else None,

            "local_time": (
                state["time"] - line["start"]
                if line else 0.0
            ),

            "duration": line["duration"] if line else 0.0,

            "overlapping_dialogue": state["overlapping_dialogue"]
        }

    def statistics(self):

        return {
            "total_actors": len(self.actor_ids),

            "total_segments": len(self.timeline),

            "speaker_segments": {
                actor_id: sum(
                    line["speaker"] == actor_id
                    for line in self.timeline
                )
                for actor_id in self.actor_ids
            },

            "conversation_duration": max(
                (line["end"] for line in self.timeline),
                default=0.0
            )
        }
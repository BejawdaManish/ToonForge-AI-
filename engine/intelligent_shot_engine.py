import math


def build_shot_plan(
    timeline,
    fps,
    frame_start,
    frame_end
):

    if not timeline:
        raise ValueError("Empty dialogue timeline")

    if fps <= 0 or frame_end < frame_start:
        raise ValueError("Invalid frame configuration")

    shots = {}

    def to_frame(seconds):

        return frame_start + math.ceil(
            seconds * fps
        )

    def add_shot(frame, shot_type, speaker, reason):

        if frame_start <= frame <= frame_end:

            shots[frame] = {
                "frame": frame,
                "shot_type": shot_type,
                "speaker": speaker,
                "reason": reason
            }

    add_shot(
        frame_start,
        "wide",
        None,
        "establishing"
    )

    for index, line in enumerate(timeline):

        speaker = line["speaker"]

        if speaker not in ("A", "B"):
            raise ValueError("Invalid speaker")

        listener = "B" if speaker == "A" else "A"

        emotion = line.get("emotion", "neutral")

        start = to_frame(line["start"])
        end = to_frame(line["end"])

        if index == 0:

            start = max(
                start,
                frame_start + round(fps * 0.4)
            )

        shot_type = "medium"
        reason = "dialogue"

        if emotion in ("confused", "surprised", "sad"):

            shot_type = "close"
            reason = "emotional_dialogue"

        if index == len(timeline) - 1:

            shot_type = "close"
            reason = "final_dialogue"

        if end > start:

            add_shot(
                start,
                shot_type,
                speaker,
                reason
            )

        if index + 1 < len(timeline):

            next_start = to_frame(
                timeline[index + 1]["start"]
            )

        else:

            next_start = frame_end + 1

        pause_frames = next_start - end

        if pause_frames >= math.ceil(fps * 0.5):

            add_shot(
                end,
                "reaction",
                listener,
                "dialogue_pause"
            )

    plan = [
        shots[frame]
        for frame in sorted(shots)
    ]

    for index, shot in enumerate(plan):

        if index + 1 < len(plan):

            shot["end_frame"] = (
                plan[index + 1]["frame"] - 1
            )

        else:

            shot["end_frame"] = frame_end

        shot["duration_frames"] = (
            shot["end_frame"] - shot["frame"] + 1
        )

    return plan

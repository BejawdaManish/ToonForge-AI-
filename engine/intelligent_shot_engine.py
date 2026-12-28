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

        import os

        if os.getenv(
            "TOONFORGE_PERSPECTIVE_CAMERA", "0"
        ) == "1":

            duration = line["end"] - line["start"]

            if shot_type == "medium" and duration >= 1.0:

                if index % 4 in (1, 3):

                    shot_type = "ots"
                    reason = "conversation_perspective"

                elif index % 4 == 2:

                    shot_type = "side"
                    reason = "cinematic_angle"

            requested = str(
                line.get("camera", "")
            ).strip().lower()

            aliases = {
                "over_the_shoulder": "ots",
                "over-the-shoulder": "ots",
                "side_view": "side",
                "rear_view": "rear",
                "closeup": "close",
                "close_up": "close"
            }

            requested = aliases.get(
                requested, requested
            )

            if (
                requested == "close"
                and shot_type == "medium"
                and emotion in ("angry", "sad", "surprised")
            ):

                shot_type = "close"
                reason = "emotional_dialogue"

            if requested in (
                "ots", "side", "rear"
            ):

                shot_type = requested
                reason = "story_camera_direction"

        if os.getenv("TOONFORGE_PERSPECTIVE_CAMERA", "0") == "1":

            if index == 0 and requested not in ("ots", "side", "rear"):
                shot_type = "medium"
                reason = "character_introduction"

            elif index % 4 == 2 and shot_type == "close":
                shot_type = "medium"
                reason = "expressive_body_language"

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

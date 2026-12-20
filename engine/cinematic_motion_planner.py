def build_motion_plan(shot_plan, fps):

    if fps <= 0:
        raise ValueError("Invalid FPS")

    movements = []

    for index, shot in enumerate(shot_plan):

        duration = shot["duration_frames"]

        if duration < fps:
            continue

        strength = 0.0

        if shot["reason"] == "final_dialogue":

            strength = 0.08

        elif shot["reason"] == "emotional_dialogue":

            strength = 0.05

        if strength == 0:
            continue

        movements.append({
            "shot_index": index,
            "shot_type": shot["shot_type"],
            "speaker": shot["speaker"],
            "start_frame": shot["frame"],
            "end_frame": shot["end_frame"],
            "strength": strength,
            "reason": shot["reason"]
        })

    return movements

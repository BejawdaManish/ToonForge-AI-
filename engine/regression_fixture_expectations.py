def expected_playback_counts(manifest, timeline, actor_count):

    total = manifest["total_frames"]
    fps = manifest["fps"]

    active_speakers = []

    for index in range(total):

        timestamp = index / fps

        active = [
            line["speaker"]
            for line in timeline
            if line["start"] <= timestamp < line["end"]
        ]

        assert len(active) <= 1, "Overlapping dialogue"

        active_speakers.append(
            active[0] if active else None
        )

    speaking = sum(
        speaker is not None
        for speaker in active_speakers
    )

    silence = total * actor_count - speaking

    transitions = sum(
        current != previous
        for previous, current in zip(
            [None] + active_speakers[:-1],
            active_speakers
        )
    )

    return {
        "frames": total,
        "speaking_checks": speaking,
        "silence_checks": silence,
        "transition_checks": transitions,
        "gap_frames": total - speaking
    }

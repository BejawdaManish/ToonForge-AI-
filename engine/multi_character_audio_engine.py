import bpy
import math
import wave

from pathlib import Path

from dialogue_sync_engine import (
    attach_audio,
    get_speaker_pose,
    get_shape
)

from emotional_lipsync_config import EmotionalLipSyncConfig

TOLERANCE = 0.0001
AUDIO_NAME = "ToonForge_Conversation"


def validate_shared_timeline(
    actors,
    manifest,
    timeline,
    cues,
    audio_path
):

    actor_ids = [
        actor["actor_id"]
        for actor in actors
    ]

    if len(actor_ids) != len(set(actor_ids)):
        raise RuntimeError("Duplicate actor IDs")

    if not set(manifest["speakers"]).issubset(actor_ids):
        raise RuntimeError("Speaker mismatch")

    fps = manifest["fps"]
    total = manifest["total_frames"]
    duration = manifest["duration"]

    if fps <= 0 or total <= 0:
        raise RuntimeError("Invalid animation settings")

    if not math.isfinite(duration):
        raise RuntimeError("Invalid duration")

    if abs(total / fps - duration) > 0.001:
        raise RuntimeError("Timeline duration mismatch")

    if len(timeline) != manifest["total_lines"]:
        raise RuntimeError("Dialogue count mismatch")

    expected_speakers = sorted({
        line["speaker"]
        for line in timeline
    })

    if manifest["speakers"] != expected_speakers:
        raise RuntimeError("Timeline speaker mismatch")

    if len(cues) != manifest["total_cues"]:
        raise RuntimeError("Cue count mismatch")

    with wave.open(str(audio_path), "rb") as wav:

        sample_rate = wav.getframerate()

        audio_duration = (
            wav.getnframes() / sample_rate
        )

    if sample_rate != manifest["sample_rate"]:
        raise RuntimeError("Sample rate mismatch")

    if abs(audio_duration - duration) > 0.001:
        raise RuntimeError("Audio duration mismatch")

    previous_end = 0.0

    for index, line in enumerate(timeline):

        start = float(line["start"])
        end = float(line["end"])

        if line["index"] != index:
            raise RuntimeError("Invalid dialogue index")

        if line["speaker"] not in actor_ids:
            raise RuntimeError("Unknown speaker")

        if not (
            math.isfinite(start)
            and math.isfinite(end)
            and 0 <= start < end <= duration
        ):
            raise RuntimeError("Invalid dialogue timing")

        if start < previous_end - TOLERANCE:
            raise RuntimeError("Overlapping dialogue")

        previous_end = end

    previous_end = 0.0

    for cue in cues:

        index = cue["line_index"]

        if not 0 <= index < len(timeline):
            raise RuntimeError("Invalid cue index")

        line = timeline[index]

        if cue["speaker"] != line["speaker"]:
            raise RuntimeError("Cue speaker mismatch")

        start = float(cue["start"])
        end = float(cue["end"])

        if not (
            math.isfinite(start)
            and math.isfinite(end)
            and 0 <= start < end <= duration + 0.001
        ):
            raise RuntimeError("Invalid cue timing")

        if start < previous_end - 0.001:
            raise RuntimeError("Overlapping mouth cues")

        if (
            start < line["start"] - 0.001
            or end > line["end"] + 0.001
        ):
            raise RuntimeError("Cue outside dialogue")

        previous_end = end

    print("SHARED TIMELINE VALIDATION: PASSED")

    return {
        "speakers": len(actor_ids),
        "dialogue_lines": len(timeline),
        "mouth_cues": len(cues),
        "sample_rate": sample_rate,
        "audio_duration": audio_duration
    }


def get_audio_strips(scene):

    editor = scene.sequence_editor

    if editor is None:
        return []

    strips = getattr(editor, "strips", None)

    if strips is None:
        strips = editor.sequences

    return [
        strip for strip in strips
        if strip.type == "SOUND"
    ]


def attach_shared_audio(
    scene,
    manifest,
    audio_path
):

    scene.frame_start = 1
    scene.frame_end = manifest["total_frames"]

    scene.render.fps = manifest["fps"]
    scene.render.fps_base = 1.0

    existing = get_audio_strips(scene)

    if any(
        strip.name != AUDIO_NAME
        for strip in existing
    ):
        raise RuntimeError(
            "Unexpected audio tracks already exist"
        )

    attach_audio(
        scene,
        audio_path,
        manifest["total_frames"]
    )

    strips = get_audio_strips(scene)

    if len(strips) != 1:
        raise RuntimeError("Duplicate audio tracks")

    sound = strips[0]

    if sound.name != AUDIO_NAME:
        raise RuntimeError("Unexpected audio name")

    if sound.frame_final_start != 1:
        raise RuntimeError("Invalid audio start frame")

    if abs(
        sound.frame_final_duration
        - manifest["total_frames"]
    ) > 1:
        raise RuntimeError("Audio frame mismatch")

    actual_path = Path(
        bpy.path.abspath(sound.sound.filepath)
    ).resolve()

    if actual_path != Path(audio_path).resolve():
        raise RuntimeError("Audio source mismatch")

    if scene.sync_mode != "AUDIO_SYNC":
        raise RuntimeError("Audio sync not enabled")

    print("SHARED AUDIO ATTACHMENT: PASSED")

    return sound


def verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
):

    total = manifest["total_frames"]
    fps = manifest["fps"]

    speaking_checks = 0
    silence_checks = 0
    transition_checks = 0
    gap_frames = 0
    maximum_error = 0.0

    previous_speaker = None

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        t = (frame - 1) / fps

        active = [
            line["speaker"]
            for line in timeline
            if line["start"] <= t < line["end"]
        ]

        if len(active) > 1:
            raise RuntimeError("Multiple active speakers")

        speaker = active[0] if active else None

        if speaker is None:
            gap_frames += 1

        if speaker != previous_speaker:
            transition_checks += 1

        previous_speaker = speaker

        for actor in actors:

            actor_id = actor["actor_id"]

            mouth = actor["mouth_rig"]["controller"]

            actual = (
                mouth.scale.x,
                mouth.scale.z
            )

            enabled = actor["profile"].enabled("lip_sync")

            if not enabled:

                expected = (1.0, 1.0)

            elif actor_id == speaker:

                expected = get_speaker_pose(
                    cues,
                    actor_id,
                    t,
                    adaptive=(
                        EmotionalLipSyncConfig.enabled()
                        and bool(actor.get(
                            "expressive_mouth_expected", {}
                        ))
                    )
                )

            else:

                expected = get_shape("X")

            expressive_targets = actor.get(
                "expressive_mouth_expected", {}
            )

            if expressive_targets:

                expressive_expected = expressive_targets[frame]

                if (
                    not enabled
                    or actor_id != speaker
                    or expected[1] <= 0.10
                ):

                    if max(
                        abs(a - b)
                        for a, b in zip(
                            expressive_expected,
                            expected
                        )
                    ) > TOLERANCE:

                        raise RuntimeError(
                            f"Protected mouth pose changed: "
                            f"{actor_id}, frame={frame}, "
                            f"time={t:.6f}, "
                            f"expected={expected}, "
                            f"expressive={expressive_expected}"
                        )

                else:

                    expected = expressive_expected

            if not all(
                math.isfinite(v) for v in actual
            ):
                raise RuntimeError("Invalid mouth pose")

            error = max(
                abs(a - b)
                for a, b in zip(actual, expected)
            )

            maximum_error = max(
                maximum_error,
                error
            )

            if error > TOLERANCE:

                raise RuntimeError(
                    f"Sync failure: {actor_id}, "
                    f"frame={frame}, error={error}"
                )

            if actor_id == speaker:

                speaking_checks += 1

            else:

                silence_checks += 1

    scene.frame_set(1)

    print("SHARED PLAYBACK VERIFICATION: PASSED")

    return {
        "frames": total,
        "speaking_checks": speaking_checks,
        "silence_checks": silence_checks,
        "transition_checks": transition_checks,
        "gap_frames": gap_frames,
        "maximum_sync_error": maximum_error
    }

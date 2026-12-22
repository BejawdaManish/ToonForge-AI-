import json
import math
import wave

from pathlib import Path

from unified_presentation_timing_engine import (
    snapshot_episode
)


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def validate_wav(path, expected_rate):

    if not path.is_file():
        raise FileNotFoundError(path)

    with wave.open(str(path), "rb") as wav:

        rate = wav.getframerate()
        channels = wav.getnchannels()
        width = wav.getsampwidth()
        samples = wav.getnframes()

        if rate != expected_rate:
            raise ValueError(f"Sample rate mismatch: {path.name}")

        if channels != 1:
            raise ValueError(f"Channel mismatch: {path.name}")

        if width != 2:
            raise ValueError(f"Sample width mismatch: {path.name}")

        if wav.getcomptype() != "NONE":
            raise ValueError("Unsupported WAV compression")

        if samples <= 0:
            raise ValueError("Empty audio")

        data = wav.readframes(samples)

        if len(data) != samples * channels * width:
            raise ValueError("Truncated WAV data")

    return {
        "file": path.name,
        "sample_rate": rate,
        "channels": channels,
        "sample_width": width,
        "samples": samples,
        "duration": samples / rate
    }


def validate_audio_timeline_consistency(
    episode_directory
):

    episode = Path(episode_directory).resolve()

    before = snapshot_episode(episode)

    audio = episode / "audio"

    story = read_json(episode / "story.json")
    timeline = read_json(audio / "timeline.json")
    manifest = read_json(audio / "audio_manifest.json")

    rate = manifest["sample_rate"]
    fps = manifest["fps"]
    frames = manifest["total_frames"]
    duration = manifest["duration"]

    if type(rate) is not int or rate != 24000:
        raise ValueError("Unsupported sample rate")

    if type(fps) is not int or fps not in (24, 30, 60):
        raise ValueError("Unsupported FPS")

    if type(frames) is not int or frames <= 0:
        raise ValueError("Invalid frame count")

    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid episode duration")

    if not (
        len(story["dialogue"])
        == len(timeline)
        == manifest["total_lines"]
        and len(timeline) > 0
    ):
        raise ValueError("Dialogue count mismatch")

    expected_samples = round(frames * rate / fps)

    tolerance = 1 / rate

    if abs(duration - frames / fps) > tolerance:
        raise ValueError("Manifest frame duration mismatch")

    entries = []

    previous_end = 0.0
    previous_pause = 0.0
    maximum_error = 0.0

    for index, (line, spoken) in enumerate(
        zip(story["dialogue"], timeline)
    ):

        if type(spoken["index"]) is not int:
            raise ValueError("Invalid dialogue index")

        if spoken["index"] != index:
            raise ValueError("Dialogue sequence mismatch")

        for key in ("speaker", "text", "emotion"):

            if line[key] != spoken[key]:
                raise ValueError(
                    f"Dialogue {key} mismatch: {index}"
                )

        expected_name = f"line_{index}.wav"

        if spoken["audio"] != expected_name:
            raise ValueError("Audio filename mismatch")

        start = spoken["start"]
        end = spoken["end"]
        length = spoken["duration"]
        pause = spoken["pause_after"]

        for value in (start, end, length, pause):

            if type(value) not in (int, float):
                raise ValueError("Invalid timeline value")

            if not math.isfinite(value):
                raise ValueError("Non-finite timeline value")

        if not 0 <= start < end <= duration:
            raise ValueError("Invalid dialogue boundaries")

        if length <= 0 or pause < 0:
            raise ValueError("Invalid duration or pause")

        if start < previous_end:
            raise ValueError("Overlapping dialogues")

        expected_start = previous_end + previous_pause

        if abs(start - expected_start) > tolerance:
            raise ValueError("Dialogue pause mismatch")

        if abs((end - start) - length) > tolerance:
            raise ValueError("Timeline duration mismatch")

        wav = validate_wav(
            audio / expected_name,
            rate
        )

        duration_error = abs(
            wav["duration"] - length
        )

        if duration_error > tolerance:
            raise ValueError(
                f"WAV duration mismatch: {index}"
            )

        maximum_error = max(
            maximum_error,
            duration_error
        )

        entries.append({
            "index": index,
            "speaker": spoken["speaker"],
            "start": start,
            "end": end,
            "timeline_duration": length,
            "wav_duration": wav["duration"],
            "duration_error": duration_error,
            "samples": wav["samples"],
            "pause_after": pause,
            "valid": True
        })

        previous_end = end
        previous_pause = pause

    if previous_end + previous_pause > duration + tolerance:
        raise ValueError("Final pause exceeds episode duration")

    conversation = validate_wav(
        audio / "conversation.wav",
        rate
    )

    if conversation["samples"] != expected_samples:
        raise ValueError("Conversation sample count mismatch")

    mixed_path = audio / "conversation_mixed.wav"

    mixed = None

    if mixed_path.exists():

        mixed = validate_wav(mixed_path, rate)

        if mixed["samples"] != expected_samples:
            raise ValueError("Mixed audio sample count mismatch")

    if snapshot_episode(episode) != before:
        raise RuntimeError("Protected production files changed")

    return {
        "schema_version": "1.0",
        "episode": episode.name,
        "total_dialogues": len(entries),
        "sample_rate": rate,
        "fps": fps,
        "total_frames": frames,
        "duration": duration,
        "expected_samples": expected_samples,
        "conversation": conversation,
        "mixed_audio": mixed,
        "maximum_duration_error": maximum_error,
        "sample_tolerance": tolerance,
        "overlapping_dialogues": 0,
        "protected_files": len(before),
        "audio_integrity": True,
        "timeline_integrity": True,
        "production_files_modified": False,
        "production_ready": False,
        "entries": entries,
        "status": "PASSED"
    }

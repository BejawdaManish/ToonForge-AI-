import json
import math
import wave
import shutil
import hashlib

from pathlib import Path


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )


def reconstruct_audio(
    source,
    destination,
    replacement,
    replacement_index
):

    source = Path(source)
    destination = Path(destination)
    replacement = Path(replacement)

    if destination.exists():
        raise FileExistsError(destination)

    manifest = read_json(
        source / "audio_manifest.json"
    )

    original_timeline = read_json(
        source / "timeline.json"
    )

    rate = manifest["sample_rate"]
    fps = manifest["fps"]

    if not 0 <= replacement_index < len(original_timeline):
        raise ValueError("Invalid replacement index")

    destination.mkdir(parents=True, exist_ok=False)

    combined = bytearray()
    timeline = []
    global_cues = []
    cursor = 0
    preserved = 0

    for index, original in enumerate(original_timeline):

        assert original["index"] == index

        audio_name = f"line_{index}.wav"
        cue_name = f"line_{index}.json"

        folder = (
            replacement
            if index == replacement_index
            else source
        )

        audio_path = destination / audio_name
        cue_path = destination / cue_name

        shutil.copy2(folder / audio_name, audio_path)
        shutil.copy2(folder / cue_name, cue_path)

        if index != replacement_index:

            assert sha256(audio_path) == sha256(
                source / audio_name
            )

            assert sha256(cue_path) == sha256(
                source / cue_name
            )

            preserved += 1

        with wave.open(str(audio_path), "rb") as wav:

            assert wav.getnchannels() == 1
            assert wav.getsampwidth() == 2
            assert wav.getframerate() == rate

            samples = wav.getnframes()

            assert samples > 0

            pcm = wav.readframes(samples)

            assert len(pcm) == samples * 2

        duration = samples / rate

        start = cursor / rate

        combined.extend(pcm)

        cursor += samples

        end = cursor / rate

        pause_samples = round(
            original["pause_after"] * rate
        )

        assert pause_samples >= 0

        updated = dict(original)

        updated.update({
            "start": start,
            "end": end,
            "duration": duration,
            "audio": audio_name,
            "cue_file": cue_name,
            "pause_after": pause_samples / rate
        })

        timeline.append(updated)

        cues = read_json(cue_path)["mouthCues"]

        assert cues

        previous_end = 0.0

        for cue in cues:

            local_start = float(cue["start"])
            local_end = float(cue["end"])

            assert math.isfinite(local_start)
            assert math.isfinite(local_end)

            assert 0 <= local_start < local_end
            assert local_start >= previous_end - 0.001
            assert local_end <= duration + 0.02
            assert cue["value"] in set("XABCDEFGH")

            previous_end = local_end

            cue_start = start + local_start

            cue_end = min(
                end,
                start + local_end
            )

            if cue_end <= cue_start:
                continue

            global_cues.append({
                "speaker": original["speaker"],
                "line_index": index,
                "start": round(cue_start, 6),
                "end": round(cue_end, 6),
                "value": cue["value"]
            })

        combined.extend(bytes(pause_samples * 2))

        cursor += pause_samples

        print(
            "LINE:", index,
            "| START:", round(start, 6),
            "| END:", round(end, 6),
            "| DURATION:", round(duration, 6),
            "| CUES:", len(cues),
            "| SOURCE:",
            "REPLACEMENT"
            if index == replacement_index
            else "PRESERVED"
        )

    total_frames = math.ceil(
        cursor * fps / rate
    )

    target_samples = round(
        total_frames * rate / fps
    )

    padding = target_samples - cursor

    assert padding >= 0

    combined.extend(bytes(padding * 2))

    duration = target_samples / rate

    assert len(combined) == target_samples * 2

    with wave.open(
        str(destination / "conversation.wav"),
        "wb"
    ) as wav:

        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(combined)

    write_json(
        destination / "timeline.json",
        timeline
    )

    write_json(
        destination / "mouth_cues.json",
        {
            "duration": duration,
            "fps": fps,
            "mouthCues": global_cues
        }
    )

    updated_manifest = dict(manifest)

    updated_manifest.update({
        "duration": duration,
        "total_frames": total_frames,
        "total_lines": len(timeline),
        "total_cues": len(global_cues),
        "audio": "conversation.wav",
        "timeline": "timeline.json",
        "mouth_cues": "mouth_cues.json",
        "audio_mixing": False,
        "mixed_audio": None,
        "mix_report": None,
        "sound_effects": 0
    })

    updated_manifest.pop(
        "mixed_audio_sha256", None
    )

    write_json(
        destination / "audio_manifest.json",
        updated_manifest
    )

    report = {
        "status": "PASSED",
        "replacement_index": replacement_index,
        "total_dialogues": len(timeline),
        "preserved_dialogues": preserved,
        "replaced_dialogues": 1,
        "original_duration": manifest["duration"],
        "new_duration": duration,
        "original_frames": manifest["total_frames"],
        "new_frames": total_frames,
        "frame_difference": (
            total_frames - manifest["total_frames"]
        ),
        "original_cues": manifest["total_cues"],
        "new_cues": len(global_cues),
        "sample_rate": rate,
        "fps": fps,
        "padding_samples": padding,
        "audio_mixing_pending": True
    }

    write_json(
        destination / "reconstruction_report.json",
        report
    )

    return report

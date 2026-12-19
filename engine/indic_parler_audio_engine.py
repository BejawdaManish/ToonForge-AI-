import json
import math
import wave
import shutil
from pathlib import Path

import audio_engine as engine

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "outputs/indic_parler_optimized"
OUTPUT = ROOT / "outputs/universal_audio/story_hi_parler"

SAMPLE_RATE = 24000
FPS = 30

engine.LANGUAGE = "hi"

OUTPUT.mkdir(parents=True, exist_ok=True)

manifest_path = OUTPUT / "audio_manifest.json"
manifest_path.unlink(missing_ok=True)

ffmpeg = shutil.which("ffmpeg")

assert ffmpeg, "FFmpeg not found"
assert engine.RHUBARB.is_file(), "Rhubarb not found"

approved = json.loads(
    (SOURCE / "timeline.json").read_text(
        encoding="utf-8-sig"
    )
)

story = json.loads(
    (ROOT / "outputs/stories/story_hi.json").read_text(
        encoding="utf-8-sig"
    )
)

assert len(approved) == len(story["dialogue"]) == 6

timeline = []
global_cues = []
combined = bytearray()
cursor = 0

for index, line in enumerate(approved):

    print("\n" + "=" * 50)
    print("PROCESSING DIALOGUE:", index + 1)
    print("=" * 50)

    original = story["dialogue"][index]

    assert line["speaker"] == original["speaker"]
    assert line["text"] == original["text"]
    assert line["emotion"] == original["emotion"]

    source = SOURCE / line["audio"]

    assert source.is_file(), f"Missing: {source}"

    audio_path = OUTPUT / f"line_{index}.wav"
    cue_path = OUTPUT / f"line_{index}.json"

    engine.normalize_audio(
        source,
        audio_path,
        ffmpeg
    )

    cues = engine.extract_cues(
        audio_path,
        cue_path
    )

    target_start = round(
        line["start"] * SAMPLE_RATE
    )

    gap_samples = target_start - cursor

    if gap_samples < 0:
        raise RuntimeError("Overlapping dialogues")

    combined.extend(bytes(gap_samples * 2))
    cursor += gap_samples

    start = cursor / SAMPLE_RATE

    with wave.open(str(audio_path), "rb") as wav:

        samples = wav.getnframes()
        pcm = wav.readframes(samples)

    combined.extend(pcm)
    cursor += samples

    end = cursor / SAMPLE_RATE

    assert abs(start - line["start"]) < 0.001
    assert abs(end - line["end"]) < 0.001

    timeline.append({
        "index": index,
        "speaker": line["speaker"],
        "text": line["text"],
        "emotion": line["emotion"],
        "start": start,
        "end": end,
        "duration": samples / SAMPLE_RATE,
        "audio": audio_path.name,
        "cue_file": cue_path.name
    })

    for cue in cues:

        cue_start = start + float(cue["start"])

        cue_end = min(
            end,
            start + float(cue["end"])
        )

        if cue_end <= cue_start:
            continue

        global_cues.append({
            "speaker": line["speaker"],
            "line_index": index,
            "start": round(cue_start, 6),
            "end": round(cue_end, 6),
            "value": cue["value"]
        })

    print("SPEAKER:", line["speaker"])
    print("START:", round(start, 3))
    print("END:", round(end, 3))
    print("MOUTH CUES:", len(cues))
    print("TIMING PRESERVATION: PASSED")

# Pad to an exact animation frame boundary.

total_frames = math.ceil(
    cursor * FPS / SAMPLE_RATE
)

target_samples = round(
    total_frames * SAMPLE_RATE / FPS
)

padding = target_samples - cursor

combined.extend(bytes(padding * 2))

duration = target_samples / SAMPLE_RATE

conversation_path = OUTPUT / "conversation.wav"

with wave.open(str(conversation_path), "wb") as wav:

    wav.setnchannels(1)
    wav.setsampwidth(2)
    wav.setframerate(SAMPLE_RATE)
    wav.writeframes(combined)

# Validate global mouth cues.

previous_end = 0.0

for cue in global_cues:

    assert 0 <= cue["start"] < cue["end"]
    assert cue["end"] <= duration + 0.001
    assert cue["start"] >= previous_end - 0.001
    assert cue["value"] in engine.VALID_SHAPES

    line = timeline[cue["line_index"]]

    assert cue["speaker"] == line["speaker"]
    assert cue["start"] >= line["start"] - 0.001
    assert cue["end"] <= line["end"] + 0.001

    previous_end = cue["end"]

(OUTPUT / "timeline.json").write_text(
    json.dumps(
        timeline,
        indent=4,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

(OUTPUT / "mouth_cues.json").write_text(
    json.dumps({
        "duration": duration,
        "fps": FPS,
        "mouthCues": global_cues
    }, indent=4),
    encoding="utf-8"
)

manifest = {
    "project": "ToonForge AI",
    "version": "1.0",
    "sample_rate": SAMPLE_RATE,
    "fps": FPS,
    "duration": duration,
    "total_frames": total_frames,
    "total_lines": len(timeline),
    "total_cues": len(global_cues),
    "speakers": sorted({
        line["speaker"] for line in timeline
    }),
    "audio": "conversation.wav",
    "timeline": "timeline.json",
    "mouth_cues": "mouth_cues.json",
    "voice_backend": "indic-parler-tts"
}

temporary = manifest_path.with_suffix(".tmp")

temporary.write_text(
    json.dumps(manifest, indent=4),
    encoding="utf-8"
)

temporary.replace(manifest_path)

print("\n" + "=" * 60)
print("INDIC PARLER AUDIO INTEGRATION SUMMARY")
print("=" * 60)

print("TOTAL DIALOGUES:", len(timeline))
print("TOTAL SPEAKERS:", len(manifest["speakers"]))
print("TOTAL MOUTH CUES:", len(global_cues))
print("SAMPLE RATE:", SAMPLE_RATE)
print("AUDIO DURATION:", round(duration, 3))
print("TOTAL FRAMES:", total_frames)
print("FRAME PADDING SAMPLES:", padding)
print("TIMING PRESERVATION: PASSED")
print("GLOBAL CUE VALIDATION: PASSED")
print("MANIFEST:", manifest_path)
print("TOONFORGE INDIC PARLER AUDIO SUCCESS")

import sys
import json
import wave
import math
import shutil
import argparse
import subprocess

from pathlib import Path

# =====================================
# CONFIGURATION
# =====================================

ROOT = Path(__file__).resolve().parents[1]

VOICES = ROOT / "assets/voices"

OUTPUT = ROOT / "outputs/universal_audio"

STORY = ROOT / "outputs/stories/story.json"

RHUBARB = ROOT / "tools/rhubarb/rhubarb.exe"

SAMPLE_RATE = 24000

FPS = 30

GAP = 0.35

MODELS = {
    "A": "en_US-lessac-medium",
    "B": "en_US-ryan-medium"
}

VALID_SHAPES = set("XABCDEFGH")


# =====================================
# TOOL VALIDATION
# =====================================

def validate_tools():

    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError("FFmpeg not found")

    if not RHUBARB.is_file():
        raise RuntimeError("Rhubarb not found")

    for model in MODELS.values():

        model_path = VOICES / (model + ".onnx")

        config_path = VOICES / (model + ".onnx.json")

        if not model_path.is_file():
            raise RuntimeError(f"Missing model: {model}")

        if not config_path.is_file():
            raise RuntimeError(f"Missing config: {model}")

    print("AUDIO TOOLS VALIDATION: PASSED")

    return ffmpeg


# =====================================
# SPEECH GENERATION
# =====================================

def generate_speech(text, speaker, destination):

    if speaker not in MODELS:
        raise ValueError(f"Unsupported speaker: {speaker}")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty dialogue")

    model = VOICES / (MODELS[speaker] + ".onnx")

    subprocess.run(
        [
            sys.executable,
            "-m",
            "piper",
            "-m",
            str(model),
            "-f",
            str(destination)
        ],
        input=text.strip() + "\n",
        text=True,
        encoding="utf-8",
        check=True
    )

    if not destination.is_file():
        raise RuntimeError("Speech generation failed")

    print("SPEECH GENERATED:", speaker)


# =====================================
# AUDIO NORMALIZATION
# =====================================

def normalize_audio(source, destination, ffmpeg):

    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel", "error",
            "-i", str(source),
            "-ac", "1",
            "-ar", str(SAMPLE_RATE),
            "-c:a", "pcm_s16le",
            str(destination)
        ],
        check=True
    )

    with wave.open(str(destination), "rb") as audio:

        if audio.getnchannels() != 1:
            raise RuntimeError("Audio must be mono")

        if audio.getframerate() != SAMPLE_RATE:
            raise RuntimeError("Incorrect sample rate")

        if audio.getsampwidth() != 2:
            raise RuntimeError("Incorrect sample width")

        if audio.getnframes() == 0:
            raise RuntimeError("Empty audio")

    print("AUDIO NORMALIZATION: PASSED")


# =====================================
# RHUBARB MOUTH CUES
# =====================================

def extract_cues(audio_path, cue_path):

    subprocess.run(
        [
            str(RHUBARB),
            "-f", "json",
            "-o", str(cue_path),
            str(audio_path)
        ],
        check=True
    )

    data = json.loads(
        cue_path.read_text(encoding="utf-8-sig")
    )

    cues = data.get("mouthCues", [])

    if not cues:
        raise RuntimeError("No mouth cues generated")

    with wave.open(str(audio_path), "rb") as audio:

        duration = (
            audio.getnframes() / audio.getframerate()
        )

    previous_end = 0.0

    for cue in cues:

        start = float(cue["start"])
        end = float(cue["end"])
        shape = cue["value"]

        if not (
            math.isfinite(start)
            and math.isfinite(end)
            and 0 <= start < end
        ):
            raise RuntimeError("Invalid cue timing")

        if start < previous_end - 0.001:
            raise RuntimeError("Overlapping mouth cues")

        if end > duration + 0.02:
            raise RuntimeError("Cue exceeds audio duration")

        if shape not in VALID_SHAPES:
            raise RuntimeError(f"Unknown shape: {shape}")

        previous_end = end

    print("MOUTH CUES GENERATED:", len(cues))
    print("CUE VALIDATION: PASSED")

    return cues


# =====================================
# PROCESS INDIVIDUAL DIALOGUE
# =====================================

def process_line(index, line, folder, ffmpeg):

    speaker = line["speaker"]
    text = line["text"]

    raw = folder / f"line_{index}_raw.wav"

    audio = folder / f"line_{index}.wav"

    cuefile = folder / f"line_{index}.json"

    generate_speech(text, speaker, raw)

    normalize_audio(raw, audio, ffmpeg)

    cues = extract_cues(audio, cuefile)

    with wave.open(str(audio), "rb") as wav:

        count = wav.getnframes()

        pcm = wav.readframes(count)

    duration = count / SAMPLE_RATE

    # Raw audio is no longer required.
    raw.unlink(missing_ok=True)

    print("SPEAKER:", speaker)
    print("DURATION:", round(duration, 3))
    print("TOTAL CUES:", len(cues))

    return {
        "speaker": speaker,
        "text": text,
        "emotion": line.get("emotion", "neutral"),
        "duration": duration,
        "samples": count,
        "pcm": pcm,
        "cues": cues,
        "audio_path": audio,
        "cue_path": cuefile
    }


# =====================================
# COMPLETE AUDIO PIPELINE
# =====================================

def generate_audio(dialogue, folder):

    if not dialogue:
        raise ValueError("No dialogue provided")

    ffmpeg = validate_tools()

    folder.mkdir(parents=True, exist_ok=True)

    manifest_path = folder / "audio_manifest.json"

    # Prevent an old manifest being mistaken for
    # a successful new generation.
    manifest_path.unlink(missing_ok=True)

    combined = bytearray()

    timeline = []

    global_cues = []

    cursor = 0

    gap_samples = round(GAP * SAMPLE_RATE)

    for index, line in enumerate(dialogue):

        print("\n" + "=" * 50)
        print("PROCESSING LINE:", index + 1)
        print("=" * 50)

        result = process_line(
            index,
            line,
            folder,
            ffmpeg
        )

        start = cursor / SAMPLE_RATE

        combined.extend(result["pcm"])

        cursor += result["samples"]

        end = cursor / SAMPLE_RATE

        timeline.append({
            "index": index,
            "speaker": result["speaker"],
            "text": result["text"],
            "emotion": result["emotion"],
            "start": start,
            "end": end,
            "duration": result["duration"],
            "audio": result["audio_path"].name,
            "cue_file": result["cue_path"].name
        })

        for cue in result["cues"]:

            cue_start = start + float(cue["start"])

            cue_end = min(
                end,
                start + float(cue["end"])
            )

            if cue_end <= cue_start:
                continue

            global_cues.append({
                "speaker": result["speaker"],
                "line_index": index,
                "start": round(cue_start, 6),
                "end": round(cue_end, 6),
                "value": cue["value"]
            })

        combined.extend(bytes(gap_samples * 2))

        cursor += gap_samples

    # Pad audio to an exact video frame boundary.

    total_frames = math.ceil(
        cursor * FPS / SAMPLE_RATE
    )

    target_samples = round(
        total_frames * SAMPLE_RATE / FPS
    )

    padding = target_samples - cursor

    combined.extend(bytes(max(0, padding) * 2))

    duration = target_samples / SAMPLE_RATE

    audio_path = folder / "conversation.wav"

    with wave.open(str(audio_path), "wb") as wav:

        wav.setnchannels(1)

        wav.setsampwidth(2)

        wav.setframerate(SAMPLE_RATE)

        wav.writeframes(combined)

    timeline_path = folder / "timeline.json"

    timeline_path.write_text(
        json.dumps(timeline, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    cues_path = folder / "mouth_cues.json"

    cues_path.write_text(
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
        "audio": audio_path.name,
        "timeline": timeline_path.name,
        "mouth_cues": cues_path.name
    }

    temporary = manifest_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(manifest, indent=4),
        encoding="utf-8"
    )

    temporary.replace(manifest_path)

    print("\n" + "=" * 50)
    print("TOONFORGE AUDIO SUMMARY")
    print("=" * 50)

    print("TOTAL LINES:", len(timeline))

    print("TOTAL SPEAKERS:", len(manifest["speakers"]))

    print("TOTAL CUES:", len(global_cues))

    print("AUDIO DURATION:", round(duration, 3))

    print("TOTAL FRAMES:", total_frames)

    print("SAMPLE RATE:", SAMPLE_RATE)

    print("AUDIO:", audio_path)

    print("TIMELINE:", timeline_path)

    print("CUES:", cues_path)

    print("MANIFEST:", manifest_path)

    print("TOONFORGE AUDIO ENGINE SUCCESS")

    return manifest


# =====================================
# COMMAND LINE
# =====================================

def main():

    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group(
        required=True
    )

    group.add_argument(
        "--test",
        action="store_true"
    )

    group.add_argument(
        "--story",
        action="store_true"
    )

    args = parser.parse_args()

    if args.test:

        dialogue = [
            {
                "speaker": "A",
                "text": "Hello, welcome to ToonForge AI.",
                "emotion": "happy"
            },
            {
                "speaker": "B",
                "text": "Wow! This actually works!",
                "emotion": "surprised"
            }
        ]

        folder = OUTPUT / "test"

    else:

        if not STORY.is_file():
            raise FileNotFoundError(STORY)

        story = json.loads(
            STORY.read_text(encoding="utf-8-sig")
        )

        dialogue = story["dialogue"]

        folder = OUTPUT / "story"

    generate_audio(dialogue, folder)


if __name__ == "__main__":

    main()

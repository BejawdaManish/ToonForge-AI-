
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

HINDI_MODELS = {
    "A": "hi_IN-pratham-medium",
    "B": "hi_IN-priyamvada-medium"
}

LANGUAGE = "en"

VOICE_CACHE = {}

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

    for model in (HINDI_MODELS if LANGUAGE == 'hi' else MODELS).values():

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

def generate_speech(
    text,
    speaker,
    destination,
    emotion="neutral",
    personality="neutral"
):

    from piper import PiperVoice

    models = HINDI_MODELS if LANGUAGE == "hi" else MODELS

    if speaker not in models:
        raise ValueError(f"Unsupported speaker: {speaker}")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty dialogue")

    model = models[speaker]

    if model not in VOICE_CACHE:
        VOICE_CACHE[model] = PiperVoice.load(
            str(VOICES / (model + ".onnx"))
        )

    voice = VOICE_CACHE[model]

    with wave.open(str(destination), "wb") as wav:
        import os

        from piper_emotional_synthesis_engine import (
            PiperEmotionalSynthesisEngine
        )

        emotional_enabled = os.getenv(
            "TOONFORGE_EMOTIONAL_VOICE", "0"
        ) == "1"

        personality_enabled = os.getenv(
            "TOONFORGE_PERSONALITY_VOICE", "0"
        ) == "1"

        synthesis_config = (
            PiperEmotionalSynthesisEngine.build_config(
                voice,
                emotion=emotion,
                enabled=emotional_enabled,
                personality=personality,
                personality_enabled=personality_enabled
            )
        )

        if synthesis_config is None:

            voice.synthesize_wav(text.strip(), wav)

        else:

            voice.synthesize_wav(
                text.strip(),
                wav,
                syn_config=synthesis_config
            )

            print(
                "UNIFIED VOICE:",
                emotion,
                "| PERSONALITY:", personality,
                "| PERSONALITY ENABLED:", personality_enabled,
                "| LENGTH:", synthesis_config.length_scale,
                "| NOISE:", synthesis_config.noise_scale,
                "| WIDTH:", synthesis_config.noise_w_scale
            )

    with wave.open(str(destination), "rb") as wav:
        if wav.getnframes() == 0:
            raise RuntimeError("Empty speech generated")

    print("SPEECH GENERATED:", speaker, LANGUAGE)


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
            "-r", "phonetic" if LANGUAGE == "hi" else "pocketSphinx",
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

def process_line(index, line, folder, ffmpeg, speech_folder=None, enhance=False):

    speaker = line["speaker"]
    text = line["text"]

    raw = folder / f"line_{index}_raw.wav"

    audio = folder / f"line_{index}.wav"

    cuefile = folder / f"line_{index}.json"

    if speech_folder is None:

        import os

        speech_text = text

        if (
            LANGUAGE == "hi"
            and os.getenv(
                "TOONFORGE_HINDI_HINGLISH_SPEECH", "0"
            ) == "1"
        ):

            from mixed_language_speech_delivery_engine import (
                MixedLanguageSpeechDeliveryEngine
            )

            preparation = (
                MixedLanguageSpeechDeliveryEngine.prepare(
                    text,
                    language="hi",
                    backend="piper"
                )
            )

            speech_text = preparation["speech_text"]

            print(
                "HINDI HINGLISH PREPARATION:",
                preparation["modified"],
                "| REVIEW:",
                preparation["review_required"]
            )

            if preparation["review_required"]:
                print(
                    "UNRESOLVED WORDS:",
                    preparation["unresolved_words"]
                )

        generate_speech(
            speech_text,
            speaker,
            raw,
            emotion=line.get("emotion", "neutral"),
            personality=line.get("voice_personality", "neutral")
        )
    else:
        from shutil import copy2
        speech_file = Path(speech_folder) / f"line_{index}_raw.wav"
        if not speech_file.is_file():
            raise FileNotFoundError(speech_file)
        copy2(speech_file, raw)
        print("PRE-GENERATED SPEECH LOADED:", index)

    normalize_audio(raw, audio, ffmpeg)

    import os

    pitch_speed_enabled = (
        enhance
        and speech_folder is None
        and os.getenv(
            "TOONFORGE_PITCH_SPEED", "0"
        ) == "1"
    )

    if pitch_speed_enabled:

        from unified_pitch_speed_engine import (
            UnifiedPitchSpeedEngine
        )

        from pitch_speed_processing_engine import (
            PitchSpeedProcessingEngine
        )

        profile = UnifiedPitchSpeedEngine.evaluate(
            text=text,
            emotion=line.get("emotion", "neutral"),
            personality=line.get(
                "voice_personality", "neutral"
            )
        )

        contextual_profile = line.get(
            "_contextual_voice_profile"
        )

        if (
            os.getenv(
                "TOONFORGE_CONTEXTUAL_VOICE", "0"
            ) == "1"
            and contextual_profile is not None
        ):

            profile = contextual_profile

            print(
                "CONTEXTUAL VOICE:",
                index + 1,
                "| INTENT:", profile["intent"],
                "| EMPHASIS:", profile["emphasis"],
                "| EMOTIONAL CARRY:", profile["emotional_carry"],
                "| PITCH:", profile["baseline_semitones"],
                "->", profile["semitones"],
                "| TEMPO:", profile["baseline_tempo"],
                "->", profile["tempo_ratio"]
            )

        pitch_report = PitchSpeedProcessingEngine.process(
            audio,
            profile,
            ffmpeg=ffmpeg
        )

        print(
            "PITCH SPEED PROCESSING:",
            index + 1,
            "| EMOTION:", profile["emotion"],
            "| PERSONALITY:", profile["personality"],
            "| SEMITONES:", profile["semitones"],
            "| TEMPO:", profile["tempo_ratio"],
            "| PROCESSED:", pitch_report["processed"]
        )

        print(
            "SPEECH DURATION:",
            round(pitch_report["before"]["duration"], 3),
            "->",
            round(pitch_report["after"]["duration"], 3)
        )

    if enhance:
        from audio_enhancement_engine import balance_audio
        enhancement = balance_audio(audio)
        print("RMS BEFORE:", round(enhancement["rms_before"], 2))
        print("RMS AFTER:", round(enhancement["rms_after"], 2))
        print("PEAK AFTER:", round(enhancement["peak_after"], 2))
        print("VOLUME BALANCING: PASSED")

    import os

    if enhance and os.getenv(
        "TOONFORGE_AUDIO_MASTERING", "0"
    ) == "1":

        from speech_clarity_peak_protection_engine import (
            SpeechClarityPeakProtectionEngine
        )

        clarity_report = (
            SpeechClarityPeakProtectionEngine.process(
                audio,
                SpeechClarityPeakProtectionEngine.evaluate(0.5),
                ffmpeg=ffmpeg
            )
        )

        print(
            "SPEECH CLARITY:",
            index + 1,
            "| PROCESSED:",
            clarity_report["processed"]
        )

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

def generate_audio(
    dialogue,
    folder,
    speech_folder=None,
    enhance=False,
    silent_frames=None
):

    if not dialogue:
        if type(silent_frames) is not int or silent_frames <= 0:
            raise ValueError(
                "Silent scenes require a positive frame count"
            )
    elif silent_frames is not None:
        raise ValueError(
            "Silent frame count is only valid without dialogue"
        )

    import os

    contextual_enabled = (
        enhance
        and speech_folder is None
        and os.getenv(
            "TOONFORGE_PITCH_SPEED", "0"
        ) == "1"
        and os.getenv(
            "TOONFORGE_CONTEXTUAL_VOICE", "0"
        ) == "1"
    )

    if contextual_enabled:

        from unified_contextual_voice_delivery_engine import (
            UnifiedContextualVoiceDeliveryEngine
        )

        dialogue = [
            {
                **line,
                "_contextual_voice_profile": (
                    UnifiedContextualVoiceDeliveryEngine.evaluate(
                        dialogue,
                        index
                    )
                )
            }
            for index, line in enumerate(dialogue)
        ]

        print(
            "CONTEXTUAL VOICE PROFILES PREPARED:",
            len(dialogue)
        )

    ffmpeg = validate_tools() if dialogue else None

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
            ffmpeg,
            speech_folder=speech_folder,
            enhance=enhance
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

        if enhance:

            from audio_enhancement_engine import dialogue_pause

            import os

            natural_rhythm = os.getenv(
                "TOONFORGE_NATURAL_SPEECH_RHYTHM", "0"
            ) == "1"

            if natural_rhythm:

                from conversational_pause_engine import (
                    ConversationalPauseEngine
                )

                pause = ConversationalPauseEngine.evaluate(
                    dialogue,
                    index
                )

                print(
                    "NATURAL SPEECH PAUSE:",
                    index + 1,
                    "| SECONDS:", pause
                )

            else:

                pause = dialogue_pause(
                    line,
                    index,
                    len(dialogue)
                )

            current_gap = round(pause * SAMPLE_RATE)

        else:

            current_gap = gap_samples

        timeline[-1]["pause_after"] = current_gap / SAMPLE_RATE

        combined.extend(bytes(current_gap * 2))

        cursor += current_gap

    # Pad audio to an exact video frame boundary.

    if not dialogue:
        total_frames = silent_frames
    else:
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

    global LANGUAGE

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

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    args = parser.parse_args()

    LANGUAGE = args.language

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

        if LANGUAGE == "hi":

            dialogue = [
                {
                    "speaker": "A",
                    "text": "\u0928\u092e\u0938\u094d\u0924\u0947\u0964",
                    "emotion": "happy"
                },
                {
                    "speaker": "B",
                    "text": "\u0906\u092a \u0915\u0948\u0938\u0947 \u0939\u0948\u0902\u0964",
                    "emotion": "happy"
                }
            ]

            folder = OUTPUT / "test_hi"

    else:

        story_path = (
            STORY.with_name("story_hi.json")
            if LANGUAGE == "hi"
            else STORY
        )

        if not story_path.is_file():
            raise FileNotFoundError(story_path)

        story = json.loads(
            story_path.read_text(encoding="utf-8-sig")
        )

        dialogue = story["dialogue"]

        folder = OUTPUT / (
            "story_hi" if LANGUAGE == "hi" else "story"
        )

        print("STORY:", story["title"])
        print("LANGUAGE:", LANGUAGE)
        print("DIALOGUE LINES:", len(dialogue))

    generate_audio(dialogue, folder)


if __name__ == "__main__":

    main()

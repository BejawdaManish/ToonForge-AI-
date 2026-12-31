import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import audio_engine as engine

from production_config import ProductionConfig
from multiscene_story_structure import validate_production_story as validate_story
from manual_voice_engine import resolve_manual_voices


def generate_production_audio(config):

    if config.voice_backend == "indic-parler" and config.language != "hi":
        raise ValueError("Indic Parler currently supports Hindi production only")

    if not config.story.is_file():
        raise FileNotFoundError(config.story)

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    validate_story(story, config.language)

    from character_voice_personality_engine import (
        CharacterVoicePersonalityEngine
    )

    voice_personalities = (
        CharacterVoicePersonalityEngine.resolve_cast(
            story.get("cast")
        )
    )

    voice_dialogue = (
        CharacterVoicePersonalityEngine.prepare_dialogue(
            story["dialogue"],
            story.get("cast")
        )
    )

    custom_voices = resolve_manual_voices(
        story,
        config.language,
        config.voice_backend
    )

    config.prepare()

    # Bilingual voice configuration
    engine.LANGUAGE = config.language

    engine.MODELS = {
        "A": "en_US-ryan-medium",
        "B": "en_US-lessac-medium"
    }

    engine.HINDI_MODELS = {
        "A": "hi_IN-pratham-medium",
        "B": "hi_IN-priyamvada-medium"
    }

    if config.voice_backend == "piper" and custom_voices:

        if config.language == "hi":
            engine.HINDI_MODELS = dict(custom_voices)
        else:
            engine.MODELS = dict(custom_voices)

    engine.FPS = config.fps
    engine.SAMPLE_RATE = config.sample_rate

    print("=" * 60)
    print("TOONFORGE PRODUCTION AUDIO")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])
    print("LANGUAGE:", config.language)
    voices = (
        engine.HINDI_MODELS
        if config.language == "hi"
        else engine.MODELS
    )

    piper_voices = dict(voices)

    if config.voice_backend == "indic-parler":
        voices = custom_voices or {
            "A": "Aman",
            "B": "Rani"
        }

    if config.voice_backend == "kokoro":
        defaults = [
            "am_adam",
            "am_michael",
            "af_bella",
            "af_heart",
            "am_fenrir"
        ]

        speakers = sorted({
            line["speaker"]
            for line in story["dialogue"]
        } | set(story.get("cast") or {}))

        if len(speakers) > len(defaults):
            raise ValueError("Too many Kokoro speakers")

        voices = custom_voices or dict(
            zip(speakers, defaults)
        )

    print("VOICE BACKEND:", config.voice_backend)
    for speaker, voice in sorted(voices.items()):
        print(f"VOICE {speaker}:", voice)
    print("DIALOGUES:", len(story["dialogue"]))

    requested_backend = config.voice_backend
    actual_backend = requested_backend
    fallback_reason = None

    if not story["dialogue"]:

        manifest = engine.generate_audio(
            dialogue=[],
            folder=config.audio,
            silent_frames=story["silent_frames"]
        )

    elif requested_backend == "kokoro":

        if not config.kokoro_python.is_file():
            raise FileNotFoundError(config.kokoro_python)

        for filename in (
            "kokoro-v1.0.onnx",
            "voices-v1.0.bin"
        ):
            model = config.kokoro_models / filename

            if not model.is_file():
                raise FileNotFoundError(model)

        with tempfile.TemporaryDirectory(
            prefix="kokoro_",
            dir=str(config.voices)
        ) as temporary:

            temporary = Path(temporary)
            speech_folder = temporary / "speech"

            request = {
                "model_dir": str(config.kokoro_models),
                "output_dir": str(speech_folder),
                "dialogue": [
                    {
                        "speaker": line["speaker"],
                        "text": line["text"],
                        "voice_model": voices[line["speaker"]],
                        "speed": 1.0
                    }
                    for line in story["dialogue"]
                ]
            }

            request_path = temporary / "request.json"

            request_path.write_text(
                json.dumps(
                    request,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            worker = (
                Path(__file__).resolve().parent
                / "kokoro_speech_worker.py"
            )

            subprocess.run(
                [
                    str(config.kokoro_python),
                    "-u",
                    str(worker),
                    "--request",
                    str(request_path)
                ],
                check=True
            )

            report = json.loads(
                (speech_folder / "kokoro_manifest.json")
                .read_text(encoding="utf-8-sig")
            )

            if report["voice_backend"] != "kokoro":
                raise RuntimeError("Kokoro backend mismatch")

            if len(report["lines"]) != len(story["dialogue"]):
                raise RuntimeError("Kokoro dialogue count mismatch")

            for index, (actual, expected) in enumerate(
                zip(report["lines"], story["dialogue"])
            ):
                if actual["index"] != index:
                    raise RuntimeError("Kokoro index mismatch")

                if actual["speaker"] != expected["speaker"]:
                    raise RuntimeError("Kokoro speaker mismatch")

                if actual["voice_model"] != voices[expected["speaker"]]:
                    raise RuntimeError("Kokoro voice mismatch")

                if actual["sample_rate"] != config.sample_rate:
                    raise RuntimeError("Kokoro sample rate mismatch")

                if not (
                    speech_folder / f"line_{index}_raw.wav"
                ).is_file():
                    raise RuntimeError("Missing Kokoro speech")

            (config.reports / "kokoro_manifest.json").write_text(
                json.dumps(report, indent=4),
                encoding="utf-8"
            )

            manifest = engine.generate_audio(
                story["dialogue"],
                config.audio,
                speech_folder=speech_folder,
                enhance=config.expressive
            )

    elif requested_backend == "indic-parler":

        with tempfile.TemporaryDirectory(
            prefix="parler_",
            dir=str(config.voices)
        ) as temporary:

            speech_folder = Path(temporary) / "speech"

            try:

                if not config.parler_python.is_file():
                    raise FileNotFoundError(config.parler_python)

                worker = (
                    Path(__file__).resolve().parent
                    / "indic_parler_speech_worker.py"
                )

                subprocess.run(
                    [
                        str(config.parler_python),
                        "-u",
                        str(worker),
                        "--story",
                        str(config.story),
                        "--output",
                        str(speech_folder)
                    ],
                    check=True
                )

                report = json.loads(
                    (speech_folder / "voice_report.json")
                    .read_text(encoding="utf-8-sig")
                )

                if len(report["lines"]) != len(story["dialogue"]):
                    raise RuntimeError("Voice report dialogue mismatch")

                for index, (actual, expected) in enumerate(
                    zip(report["lines"], story["dialogue"])
                ):

                    if actual["index"] != index:
                        raise RuntimeError("Voice index mismatch")

                    for key in ("speaker", "text", "emotion"):

                        if actual[key] != expected[key]:
                            raise RuntimeError(
                                f"Voice report mismatch: {key}"
                            )

                    if actual["voice"] != voices[expected["speaker"]]:
                        raise RuntimeError("Selected voice mismatch")

                    if not (
                        speech_folder / f"line_{index}_raw.wav"
                    ).is_file():
                        raise RuntimeError("Missing generated speech")

                (config.reports / "voice_report.json").write_text(
                    json.dumps(
                        report,
                        indent=4,
                        ensure_ascii=False
                    ),
                    encoding="utf-8"
                )

            except (
                OSError,
                subprocess.SubprocessError,
                RuntimeError,
                ValueError,
                KeyError,
                TypeError
            ) as error:

                if custom_voices is not None:
                    raise RuntimeError(
                        "Custom voice generation failed. "
                        "Fallback disabled to preserve character voices."
                    ) from error

                actual_backend = "piper"
                fallback_reason = str(error)

                print("INDIC PARLER FAILED:", error)
                print("AUTOMATIC FALLBACK: PIPER")

            if actual_backend == "indic-parler":

                manifest = engine.generate_audio(
                    story["dialogue"],
                    config.audio,
                    speech_folder=speech_folder,
                    enhance=config.expressive
                )

            else:

                manifest = engine.generate_audio(
                    voice_dialogue,
                    config.audio,
                    enhance=config.expressive
                )

    else:

        manifest = engine.generate_audio(
            voice_dialogue,
            config.audio,
            enhance=config.expressive
        )

    import os

    manifest["emotional_voice"] = {
        "enabled": (
            actual_backend == "piper"
            and os.getenv(
                "TOONFORGE_EMOTIONAL_VOICE", "0"
            ) == "1"
        ),
        "profile_version": 1,
        "backend": actual_backend
    }

    print(
        "EMOTIONAL PIPER VOICE ENABLED:",
        manifest["emotional_voice"]["enabled"]
    )

    manifest["personality_voice"] = {
        "enabled": (
            actual_backend == "piper"
            and os.getenv(
                "TOONFORGE_PERSONALITY_VOICE", "0"
            ) == "1"
        ),
        "profile_version": 1,
        "backend": actual_backend,
        "personalities": voice_personalities
    }

    print(
        "PERSONALITY VOICE ENABLED:",
        manifest["personality_voice"]["enabled"]
    )

    print("VOICE PERSONALITIES:", voice_personalities)

    manifest["natural_speech_rhythm"] = {
        "enabled": (
            config.expressive
            and os.getenv(
                "TOONFORGE_NATURAL_SPEECH_RHYTHM", "0"
            ) == "1"
        ),
        "profile_version": 1,
        "backend": actual_backend
    }

    print(
        "NATURAL SPEECH RHYTHM ENABLED:",
        manifest["natural_speech_rhythm"]["enabled"]
    )

    manifest["pitch_speed"] = {
        "enabled": (
            config.expressive
            and actual_backend == "piper"
            and os.getenv(
                "TOONFORGE_PITCH_SPEED", "0"
            ) == "1"
        ),
        "profile_version": 1,
        "backend": actual_backend,
        "processor": "ffmpeg_rubberband",
        "formant_preservation": True
    }

    print(
        "PITCH SPEED ENABLED:",
        manifest["pitch_speed"]["enabled"]
    )

    manifest["contextual_voice"] = {
        "enabled": (
            manifest["pitch_speed"]["enabled"]
            and os.getenv(
                "TOONFORGE_CONTEXTUAL_VOICE", "0"
            ) == "1"
        ),
        "profile_version": 1,
        "backend": actual_backend,
        "intent_recognition": "rule_based",
        "emotional_history": "speaker_isolated",
        "emphasis_mode": "dialogue_level"
    }

    print(
        "CONTEXTUAL VOICE ENABLED:",
        manifest["contextual_voice"]["enabled"]
    )

    manifest["hindi_hinglish_speech"] = {
        "enabled": (
            config.language == "hi"
            and os.getenv(
                "TOONFORGE_HINDI_HINGLISH_SPEECH", "0"
            ) == "1"
        ),
        "profile_version": 1,
        "language": config.language,
        "backend": actual_backend
    }

    print(
        "HINDI HINGLISH SPEECH ENABLED:",
        manifest["hindi_hinglish_speech"]["enabled"]
    )

    manifest["audio_enhancements"] = config.expressive
    manifest["requested_voice_backend"] = requested_backend
    manifest["voice_backend"] = actual_backend
    manifest["fallback_used"] = actual_backend != requested_backend
    manifest["fallback_reason"] = fallback_reason
    manifest["selected_voices"] = (
        voices if actual_backend in ("indic-parler", "kokoro")
        else piper_voices
    )
    manifest["strict_voice_selection"] = custom_voices is not None

    if config.expressive:

        from audio_mixing_engine import mix_audio

        mix_report = mix_audio(
            config.audio,
            config.audio / "conversation_mixed.wav"
        )

        if mix_report["status"] != "PASSED":
            raise RuntimeError("Audio mixing failed")

        if mix_report["total_frames"] != manifest["total_frames"]:
            raise RuntimeError("Mixed audio frame mismatch")

        if mix_report["total_cues"] != manifest["total_cues"]:
            raise RuntimeError("Mixed audio cue mismatch")

        manifest["audio_mastering"] = mix_report.get(
            "audio_mastering",
            {"enabled": False, "processed": False}
        )

        manifest["audio_mixing"] = True
        manifest["mixed_audio"] = "conversation_mixed.wav"
        manifest["mix_report"] = "mix_report.json"
        manifest["sound_effects"] = len(mix_report["effects"])

        import hashlib

        manifest["mixed_audio_sha256"] = hashlib.sha256(
            (config.audio / "conversation_mixed.wav").read_bytes()
        ).hexdigest()

    else:

        manifest["audio_mixing"] = False
        manifest["mixed_audio"] = None
        manifest["mix_report"] = None
        manifest["sound_effects"] = 0

    manifest_path = config.audio / "audio_manifest.json"

    temporary = manifest_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(manifest, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    temporary.replace(manifest_path)

    print("REQUESTED BACKEND:", requested_backend)
    print("ACTUAL BACKEND:", actual_backend)
    print("FALLBACK USED:", manifest["fallback_used"])

    if manifest["total_lines"] != len(story["dialogue"]):
        raise RuntimeError("Dialogue count mismatch")

    expected_speakers = sorted({
        line["speaker"]
        for line in story["dialogue"]
    })

    if story["dialogue"]:
        if manifest["total_cues"] <= 0:
            raise RuntimeError("No mouth cues generated")
    elif manifest["total_cues"] != 0:
        raise RuntimeError("Unexpected silent scene mouth cues")

    if manifest["speakers"] != expected_speakers:
        raise RuntimeError("Speaker mismatch")

    print("=" * 60)
    print("PRODUCTION AUDIO VALIDATION: PASSED")
    print("OUTPUT:", config.audio)
    print("TOONFORGE PRODUCTION AUDIO SUCCESS")
    print("=" * 60)

    return manifest


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--voice-backend",
        choices=["piper", "indic-parler", "kokoro"],
        default="piper"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        voice_backend=args.voice_backend
    )

    generate_production_audio(config)


if __name__ == "__main__":
    main()
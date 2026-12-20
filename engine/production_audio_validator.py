import json
import wave
import hashlib


def resolve_production_audio(config, manifest):

    speech = config.audio / "conversation.wav"

    if not speech.is_file():
        raise FileNotFoundError(speech)

    if not manifest.get("audio_mixing", False):
        return speech

    if manifest.get("mixed_audio") != "conversation_mixed.wav":
        raise RuntimeError("Invalid mixed audio filename")

    if manifest.get("mix_report") != "mix_report.json":
        raise RuntimeError("Invalid mix report filename")

    mixed = config.audio / "conversation_mixed.wav"

    report_path = config.audio / "mix_report.json"

    for path in (mixed, report_path):

        if not path.is_file():
            raise FileNotFoundError(path)

    report = json.loads(
        report_path.read_text(encoding="utf-8-sig")
    )

    if report["status"] != "PASSED":
        raise RuntimeError("Audio mix validation failed")

    if not report["speech_preserved"]:
        raise RuntimeError("Speech preservation failed")

    if report["total_frames"] != manifest["total_frames"]:
        raise RuntimeError("Mixed audio frame mismatch")

    if report["total_cues"] != manifest["total_cues"]:
        raise RuntimeError("Mixed audio cue mismatch")

    if len(report["effects"]) != manifest["sound_effects"]:
        raise RuntimeError("Sound effect count mismatch")

    expected_samples = round(
        manifest["total_frames"]
        * manifest["sample_rate"]
        / manifest["fps"]
    )

    with wave.open(str(speech), "rb") as original:

        with wave.open(str(mixed), "rb") as final:

            if original.getparams() != final.getparams():
                raise RuntimeError("Mixed audio format mismatch")

            if final.getnframes() != expected_samples:
                raise RuntimeError("Mixed audio sample mismatch")

            if final.getframerate() != manifest["sample_rate"]:
                raise RuntimeError("Mixed audio sample rate mismatch")

            if final.getnchannels() != 1:
                raise RuntimeError("Mixed audio channel mismatch")

            if final.getsampwidth() != 2:
                raise RuntimeError("Mixed audio sample width mismatch")

            data = final.readframes(expected_samples)

            if len(data) != expected_samples * 2:
                raise RuntimeError("Truncated mixed audio")

    if report["samples"] != expected_samples:
        raise RuntimeError("Mix report sample mismatch")

    if "mixed_audio_sha256" in manifest:

        actual = hashlib.sha256(
            mixed.read_bytes()
        ).hexdigest()

        if actual != manifest["mixed_audio_sha256"]:
            raise RuntimeError("Mixed audio fingerprint mismatch")

    return mixed

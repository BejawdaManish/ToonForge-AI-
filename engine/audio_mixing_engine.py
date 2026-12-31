import json
import math
import wave
import hashlib

from array import array
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ASSETS = ROOT / "assets" / "audio"

SAMPLE_RATE = 24000
MUSIC_GAIN = 0.55
DUCK_GAIN = 0.40
PEAK_LIMIT = -1.0


def read_audio(path):

    with wave.open(str(path), "rb") as wav:

        assert wav.getframerate() == SAMPLE_RATE
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2

        samples = array(
            "h",
            wav.readframes(wav.getnframes())
        )

    if not samples:
        raise RuntimeError(f"Empty audio: {path}")

    return [sample / 32768.0 for sample in samples]


def rms_db(samples):

    rms = math.sqrt(
        sum(x * x for x in samples) / len(samples)
    )

    return 20 * math.log10(max(rms, 1e-10))


def plan_effects(timeline):

    effects = []

    for index, line in enumerate(timeline):

        emotion = line["emotion"]

        if index == len(timeline) - 1:

            asset = "punchline_chime.wav"
            gain = 0.35

        elif index == len(timeline) - 2:

            asset = "awkward_moment.wav"
            gain = 0.25

        elif emotion == "surprised":

            asset = "surprise.wav"
            gain = 0.30

        elif emotion == "confused":

            asset = "comedy_pop.wav"
            gain = 0.25

        else:
            continue

        effects.append({
            "line_index": index,
            "asset": asset,
            "start": line["end"],
            "gain": gain
        })

    return effects


def mix_audio(folder, output, silent_ranges=None):

    folder = Path(folder)
    output = Path(output)

    speech_path = folder / "conversation.wav"

    assert speech_path.resolve() != output.resolve()

    original_hash = hashlib.sha256(
        speech_path.read_bytes()
    ).hexdigest()

    speech = read_audio(speech_path)

    timeline = json.loads(
        (folder / "timeline.json").read_text(
            encoding="utf-8-sig"
        )
    )

    manifest = json.loads(
        (folder / "audio_manifest.json").read_text(
            encoding="utf-8-sig"
        )
    )

    count = len(speech)

    assert manifest["sample_rate"] == SAMPLE_RATE

    assert count == round(
        manifest["total_frames"]
        * SAMPLE_RATE / manifest["fps"]
    )

    music = read_audio(
        ASSETS / "music" / "playful_comedy.wav"
    )

    duck = [1.0] * count

    attack = round(0.08 * SAMPLE_RATE)
    release = round(0.18 * SAMPLE_RATE)

    for line in timeline:

        start = round(line["start"] * SAMPLE_RATE)
        end = round(line["end"] * SAMPLE_RATE)

        assert 0 <= start < end <= count

        for i in range(max(0, start - attack), start):

            progress = (i - start + attack) / attack

            gain = 1 - (1 - DUCK_GAIN) * progress

            duck[i] = min(duck[i], gain)

        for i in range(start, end):

            duck[i] = min(duck[i], DUCK_GAIN)

        for i in range(end, min(count, end + release)):

            progress = (i - end) / release

            gain = DUCK_GAIN + (1 - DUCK_GAIN) * progress

            duck[i] = min(duck[i], gain)

    fade_in = round(0.35 * SAMPLE_RATE)
    fade_out = round(0.65 * SAMPLE_RATE)

    music_gain = MUSIC_GAIN if timeline else 1.0

    music_levels = [music_gain] * count

    for start, end in silent_ranges or []:

        start = max(0, round(start * SAMPLE_RATE))
        end = min(count, round(end * SAMPLE_RATE))

        ramp = max(1, round(0.2 * SAMPLE_RATE))

        for i in range(start, end):

            blend = min(
                1.0,
                (i - start) / ramp,
                (end - 1 - i) / ramp
            )

            music_levels[i] = (
                music_gain + (1.0 - music_gain) * blend
            )

    music_track = []

    for i in range(count):

        fade = min(
            1.0,
            i / fade_in,
            (count - 1 - i) / fade_out
        )

        music_track.append(
            music[i % len(music)]
            * music_levels[i]
            * duck[i]
            * fade
        )

    mixed = [
        voice + background
        for voice, background in zip(
            speech, music_track
        )
    ]

    effects = plan_effects(timeline)

    applied = []

    for effect in effects:

        index = effect["line_index"]

        start = round(
            effect["start"] * SAMPLE_RATE
        )

        if index + 1 < len(timeline):

            stop = round(
                timeline[index + 1]["start"]
                * SAMPLE_RATE
            )

        else:
            stop = count

        sound = read_audio(
            ASSETS / "sfx" / effect["asset"]
        )

        length = min(
            len(sound),
            stop - start,
            count - start
        )

        if length <= 0:
            continue

        fade = min(
            round(0.025 * SAMPLE_RATE),
            max(1, length // 2)
        )

        for i in range(length):

            envelope = min(
                1.0,
                i / fade,
                (length - 1 - i) / fade
            )

            mixed[start + i] += (
                sound[i]
                * effect["gain"]
                * envelope
            )

        applied.append({
            **effect,
            "duration": length / SAMPLE_RATE
        })

        print(
            "SFX:", effect["asset"],
            "| TIME:", round(effect["start"], 3)
        )

    peak = max(abs(x) for x in mixed)

    ceiling = 10 ** (PEAK_LIMIT / 20)

    master_gain = min(
        1.0,
        ceiling / max(peak, 1e-10)
    )

    mixed = [x * master_gain for x in mixed]

    pcm = array(
        "h",
        (
            max(-32768, min(32767, round(x * 32767)))
            for x in mixed
        )
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    temporary = output.with_suffix(".tmp.wav")

    with wave.open(str(temporary), "wb") as wav:

        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())

    temporary.replace(output)

    assert len(pcm) == count

    assert hashlib.sha256(
        speech_path.read_bytes()
    ).hexdigest() == original_hash

    report = {
        "status": "PASSED",
        "sample_rate": SAMPLE_RATE,
        "samples": count,
        "duration": count / SAMPLE_RATE,
        "total_frames": manifest["total_frames"],
        "total_cues": manifest["total_cues"],
        "voice_rms_dbfs": rms_db(speech),
        "music_rms_dbfs": rms_db(music_track),
        "mixed_rms_dbfs": rms_db(mixed),
        "peak_dbfs": 20 * math.log10(
            max(max(abs(x) for x in mixed), 1e-10)
        ),
        "master_gain": master_gain,
        "ducking": True,
        "effects": applied,
        "speech_preserved": True
    }

    import os

    mastering_enabled = (
        os.getenv("TOONFORGE_AUDIO_MASTERING", "0") == "1"
    )

    if mastering_enabled:

        from unified_audio_mastering_engine import (
            UnifiedAudioMasteringEngine
        )

        mastering = UnifiedAudioMasteringEngine.process(
            output,
            strength=1.0,
            target_lufs=-16.0,
            noise_floor_dbfs=None,
            clarity_enabled=False
        )

        after = mastering["after"]

        if after["samples"] != count:
            raise RuntimeError("Mastering sample mismatch")

        if hashlib.sha256(
            speech_path.read_bytes()
        ).hexdigest() != original_hash:
            raise RuntimeError("Original speech changed")

        report["pre_mastering_rms_dbfs"] = (
            report["mixed_rms_dbfs"]
        )

        report["pre_mastering_peak_dbfs"] = (
            report["peak_dbfs"]
        )

        report["mixed_rms_dbfs"] = after["rms_dbfs"]

        report["peak_dbfs"] = after["sample_peak_dbfs"]

        report["audio_mastering"] = {
            "enabled": True,
            "processed": mastering["processed"],
            "target_lufs": -16.0,
            "integrated_lufs_before": (
                mastering["before"]["integrated_lufs"]
            ),
            "integrated_lufs_after": (
                after["integrated_lufs"]
            ),
            "true_peak_dbtp": after["true_peak_dbtp"],
            "samples": after["samples"],
            "target_reached": mastering.get(
                "target_reached", False
            ),
            "stages": {
                name: stage["processed"]
                for name, stage in mastering["stages"].items()
            }
        }

        print(
            "AUDIO MASTERING:",
            mastering["before"]["integrated_lufs"],
            "->",
            after["integrated_lufs"],
            "LUFS"
        )

        print(
            "MASTERED TRUE PEAK:",
            after["true_peak_dbtp"]
        )

        print("MASTERING TIMING PRESERVATION: PASSED")

    (output.parent / "mix_report.json").write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("=" * 60)
    print("TOONFORGE AUTOMATIC AUDIO MIX SUMMARY")
    print("=" * 60)

    print("DURATION:", round(report["duration"], 3))
    print("FRAMES:", report["total_frames"])
    print("MOUTH CUES:", report["total_cues"])
    print("SOUND EFFECTS:", len(applied))
    print("VOICE RMS:", round(report["voice_rms_dbfs"], 2))
    print("MUSIC RMS:", round(report["music_rms_dbfs"], 2))
    print("MIXED RMS:", round(report["mixed_rms_dbfs"], 2))
    print("PEAK:", round(report["peak_dbfs"], 2))
    print("MUSIC DUCKING: ENABLED")
    print("ORIGINAL SPEECH PRESERVATION: PASSED")
    print("TIMING PRESERVATION: PASSED")
    print("TOONFORGE AUTOMATIC AUDIO MIX SUCCESS")

    return report

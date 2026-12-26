import bpy
import sys
import os
import json
import time
import hashlib

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from dialogue_sync_engine import load_audio_data
from production_animation_engine import build_production_animation
from production_audio_validator import resolve_production_audio
from emotional_lipsync_config import EmotionalLipSyncConfig
from audio_speech_intensity_engine import AudioSpeechIntensityEngine

started = time.perf_counter()

enabled = EmotionalLipSyncConfig.enabled()

mode = "enabled" if enabled else "disabled"

folder = ROOT / "outputs/episodes/17/audio"

output = ROOT / "outputs/emotional_lipsync_regression"

output.mkdir(parents=True, exist_ok=True)

original_hashes = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in folder.iterdir()
    if path.is_file()
}

manifest, timeline, cues, speech = load_audio_data(
    str(folder)
)

audio_path = resolve_production_audio(
    SimpleNamespace(audio=folder),
    manifest
)

intensity_calls = []

original_analyze = AudioSpeechIntensityEngine.analyze

def tracked_analyze(*args, **kwargs):

    result = original_analyze(*args, **kwargs)

    intensity_calls.append({
        "source": str(args[0]),
        "frames": result["total_frames"],
        "sample_rate": result["sample_rate"],
        "peak_rms": result["peak_rms"]
    })

    return result

AudioSpeechIntensityEngine.analyze = staticmethod(
    tracked_analyze
)

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

characters = [
    ("A", "teacher_01"),
    ("B", "student_01")
]

actors, report = build_production_animation(
    scene,
    characters,
    manifest,
    timeline,
    cues,
    audio_path
)

assert len(intensity_calls) == int(enabled)

if enabled:

    assert Path(intensity_calls[0]["source"]).resolve() == (
        folder / "conversation.wav"
    ).resolve()

    assert intensity_calls[0]["frames"] == manifest["total_frames"]

    assert intensity_calls[0]["peak_rms"] > 0

poses = {}

speaker_checks = 0
silence_checks = 0
closed_checks = 0

for frame in range(1, manifest["total_frames"] + 1):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    t = (frame - 1) / manifest["fps"]

    for actor in actors:

        actor_id = actor["actor_id"]

        mouth = actor["mouth_rig"]["controller"]

        pose = (
            float(mouth.scale.x),
            float(mouth.scale.z)
        )

        poses.setdefault(actor_id, []).append(pose)

        speaking = any(
            line["speaker"] == actor_id
            and line["start"] <= t < line["end"]
            for line in timeline
        )

        if speaking:

            speaker_checks += 1

            if enabled:

                active = next(
                    (
                        cue for cue in cues
                        if cue["speaker"] == actor_id
                        and cue["start"] <= t < cue["end"]
                    ),
                    None
                )

                if active and active["value"] in ("A", "X"):

                    expected = (
                        (0.85, 0.045)
                        if active["value"] == "A"
                        else (0.80, 0.10)
                    )

                    assert max(
                        abs(a - b)
                        for a, b in zip(pose, expected)
                    ) <= 0.0001

                    closed_checks += 1

        else:

            assert max(
                abs(a - b)
                for a, b in zip(pose, (0.80, 0.10))
            ) <= 0.0001

            silence_checks += 1

final_hashes = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in folder.iterdir()
    if path.is_file()
}

assert original_hashes == final_hashes

summary = {
    "mode": mode,
    "characters": len(actors),
    "frames": manifest["total_frames"],
    "fps": manifest["fps"],
    "actor_frames": len(actors) * manifest["total_frames"],
    "speaker_checks": speaker_checks,
    "silence_checks": silence_checks,
    "closed_phoneme_checks": closed_checks,
    "speech_intensity_calls": len(intensity_calls),
    "original_audio_preserved": True,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

result = {
    "summary": summary,
    "intensity_analysis": intensity_calls,
    "mouth_poses": poses,
    "production": report
}

report_path = output / f"{mode}_report.json"

report_path.write_text(
    json.dumps(result, indent=2),
    encoding="utf-8"
)

print("=" * 60)
print("EMOTIONAL LIPSYNC PRODUCTION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report_path)
print("EMOTIONAL LIPSYNC PRODUCTION SUCCESS")

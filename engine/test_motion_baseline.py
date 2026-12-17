import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from motion_analysis_engine import analyze_motion

from personality_engine import load_profile

from universal_controller_engine import (
    build_controllers
)

from universal_facial_engine import build_face

from universal_lipsync_engine import build_mouth

from dialogue_sync_engine import load_audio_data

from unified_personality_engine import (
    animate_personality
)

started = time.perf_counter()

manifest, timeline, cues, audio_path = (
    load_audio_data("test")
)

fps = manifest["fps"]
total = manifest["total_frames"]

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

results = []

# Verify the analysis engine using constant motion.

constant = analyze_motion(
    [(0.0, 0.0, 0.0)] * 10,
    fps
)

assert constant["velocity"]["maximum"] == 0
assert constant["acceleration"]["maximum"] == 0
assert constant["jerk"]["maximum"] == 0

for natural in (False, True):

    mode = "natural" if natural else "original"

    for path in templates:

        profile = load_profile(path.stem)

        for speaker in ("A", "B"):

            bpy.ops.wm.open_mainfile(
                filepath=str(path)
            )

            scene = bpy.context.scene

            rig = build_controllers(scene)
            face = build_face(scene, rig)
            mouth = build_mouth(scene, rig)

            animate_personality(
                scene,
                rig,
                face,
                mouth,
                manifest,
                timeline,
                cues,
                speaker,
                profile,
                natural_pose=natural
            )

            controls = [
                *rig["arms"].values(),
                *rig["elbows"].values(),
                *rig["hands"].values()
            ]

            assert len(controls) == 6

            samples = {
                obj.name: []
                for obj in controls
            }

            for frame in range(1, total + 1):

                scene.frame_set(frame)

                bpy.context.view_layer.update()

                for obj in controls:

                    samples[obj.name].append(
                        tuple(obj.rotation_euler)
                    )

            metrics = {
                name: analyze_motion(values, fps)
                for name, values in samples.items()
            }

            result = {
                "character": path.stem,
                "personality": profile.type,
                "speaker": speaker,
                "mode": mode,
                "frames": total,
                "controllers": len(controls),
                "metrics": metrics
            }

            results.append(result)

            print("\nMOTION BASELINE")
            print("CHARACTER:", path.stem)
            print("SPEAKER:", speaker)
            print("MODE:", mode)

            for metric in (
                "displacement",
                "velocity",
                "acceleration",
                "jerk"
            ):

                maximum = max(
                    values[metric]["maximum"]
                    for values in metrics.values()
                )

                print(
                    "MAXIMUM", metric.upper(),
                    ":", round(maximum, 6)
                )

            print("STATUS: PASSED")

summary = {
    "characters": len(templates),
    "animation_modes": 2,
    "total_tests": len(results),
    "passed": len(results),
    "failed": 0,
    "animation_frames": sum(
        r["frames"] for r in results
    ),
    "controller_tracks": sum(
        r["controllers"] for r in results
    ),
    "rotation_samples": sum(
        r["frames"] * r["controllers"]
        for r in results
    )
}

for mode in ("original", "natural"):

    tracks = [
        metric
        for result in results
        if result["mode"] == mode
        for metric in result["metrics"].values()
    ]

    summary[mode] = {}

    for name in (
        "displacement",
        "velocity",
        "acceleration",
        "jerk"
    ):

        summary[mode][name] = {
            "maximum": max(
                track[name]["maximum"]
                for track in tracks
            ),
            "mean_track_rms": sum(
                track[name]["rms"]
                for track in tracks
            ) / len(tracks)
        }

summary["execution_time"] = round(
    time.perf_counter() - started, 3
)

output = ROOT / "outputs/smooth_transitions"

output.mkdir(parents=True, exist_ok=True)

report = output / "motion_baseline_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MOTION BASELINE ANALYSIS SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE MOTION BASELINE SUCCESS")

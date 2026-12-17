import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from universal_facial_engine import build_face
from universal_lipsync_engine import build_mouth
from personality_engine import load_all_profiles
from unified_personality_engine import animate_personality
from dialogue_sync_engine import load_audio_data
from motion_analysis_engine import analyze_motion

started = time.perf_counter()

profiles = load_all_profiles()

manifest, timeline, cues, audio_path = load_audio_data("test")

fps = manifest["fps"]
total = manifest["total_frames"]

TOLERANCE = 0.0001

results = []


def capture_animation(character_id, speaker, smooth):

    template = (
        ROOT / "assets/characters/templates"
        / f"{character_id}.blend"
    )

    bpy.ops.wm.open_mainfile(
        filepath=str(template)
    )

    scene = bpy.context.scene

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    profile = profiles[character_id]

    stats = animate_personality(
        scene,
        rig,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker,
        profile,
        natural_pose=True,
        smooth_transitions=smooth
    )

    controls = [
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values()
    ]

    protected = [
        rig["root"],
        rig["head"],
        mouth_rig["controller"]
    ]

    for side in ("Left", "Right"):

        protected.append(
            face["eyes"][side]["controller"]
        )

        protected.append(
            face["brows"][side]["controller"]
        )

    tracks = {
        obj.name: []
        for obj in controls
    }

    protected_frames = []

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for obj in controls:

            rotation = tuple(obj.rotation_euler)

            assert all(
                math.isfinite(v)
                for v in rotation
            )

            tracks[obj.name].append(rotation)

        protected_frames.append(
            tuple(
                value
                for obj in protected
                for channel in (
                    obj.location,
                    obj.rotation_euler,
                    obj.scale
                )
                for value in channel
            )
        )

    metrics = {
        name: analyze_motion(samples, fps)
        for name, samples in tracks.items()
    }

    assert stats["frames"] == total
    assert stats["gesture_keyframes"] == total * 6
    assert stats["mouth_checks"] == total

    assert stats["smooth_transitions"] == smooth

    assert bool(
        scene["smooth_transition_animation"]
    ) == smooth

    return {
        "statistics": stats,
        "metrics": metrics,
        "protected": protected_frames,
        "tracks": tracks
    }


for character_id in sorted(profiles):

    for speaker in ("A", "B"):

        baseline = capture_animation(
            character_id, speaker, False
        )

        smooth = capture_animation(
            character_id, speaker, True
        )

        protected_checks = 0
        maximum_error = 0.0

        for before, after in zip(
            baseline["protected"],
            smooth["protected"]
        ):

            assert len(before) == len(after)

            for a, b in zip(before, after):

                assert math.isfinite(a)
                assert math.isfinite(b)

                error = abs(a - b)

                maximum_error = max(
                    maximum_error, error
                )

                assert error <= TOLERANCE

                protected_checks += 1

        transition_stats = (
            smooth["statistics"]
            ["transition_statistics"]
        )

        assert transition_stats["total_frames"] == total
        assert transition_stats["transitions"] > 0
        assert transition_stats["blended_frames"] > 0

        changed_samples = 0

        for name in baseline["tracks"]:

            for a, b in zip(
                baseline["tracks"][name],
                smooth["tracks"][name]
            ):

                if max(
                    abs(x - y)
                    for x, y in zip(a, b)
                ) > 1e-6:

                    changed_samples += 1

        assert changed_samples > 0

        results.append({
            "character": character_id,
            "speaker": speaker,
            "frames": total,
            "protected_checks": protected_checks,
            "maximum_protected_error": maximum_error,
            "changed_samples": changed_samples,
            "transitions": transition_stats,
            "baseline_metrics": baseline["metrics"],
            "smooth_metrics": smooth["metrics"],
            "status": "passed"
        })

        print("\nCHARACTER:", character_id)
        print("SPEAKER:", speaker)
        print("PROTECTED CHECKS:", protected_checks)
        print("CHANGED SAMPLES:", changed_samples)
        print("TRANSITIONS:", transition_stats)
        print("STATUS: PASSED")


comparison = {}

for metric in (
    "displacement",
    "velocity",
    "acceleration",
    "jerk"
):

    before = [
        track[metric]["maximum"]
        for result in results
        for track in result["baseline_metrics"].values()
    ]

    after = [
        track[metric]["maximum"]
        for result in results
        for track in result["smooth_metrics"].values()
    ]

    baseline_peak = max(before)
    smooth_peak = max(after)

    reduction = (
        100 * (baseline_peak - smooth_peak)
        / baseline_peak
        if baseline_peak > 0
        else None
    )

    comparison[metric] = {
        "baseline_peak": baseline_peak,
        "smooth_peak": smooth_peak,
        "reduction_percent": reduction
    }


summary = {
    "characters": len(profiles),
    "total_tests": len(results),
    "passed": len(results),
    "failed": 0,
    "animation_runs": len(results) * 2,
    "frames": sum(r["frames"] for r in results),
    "protected_checks": sum(
        r["protected_checks"] for r in results
    ),
    "changed_samples": sum(
        r["changed_samples"] for r in results
    ),
    "transitions": sum(
        r["transitions"]["transitions"]
        for r in results
    ),
    "interruptions": sum(
        r["transitions"]["interruptions"]
        for r in results
    ),
    "maximum_protected_error": max(
        r["maximum_protected_error"]
        for r in results
    ),
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

output = ROOT / "outputs/smooth_transitions"

output.mkdir(parents=True, exist_ok=True)

report = output / "unified_smooth_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "motion_comparison": comparison,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("UNIFIED SMOOTH ANIMATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("\nMOTION COMPARISON")

for metric, values in comparison.items():

    print(metric.upper(), ":", values)

print("REPORT:", report)
print("TOONFORGE UNIFIED SMOOTH SUCCESS")

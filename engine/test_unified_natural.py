import bpy
import sys
import json
import time
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_profile
from universal_controller_engine import build_controllers
from universal_facial_engine import build_face
from universal_lipsync_engine import build_mouth
from dialogue_sync_engine import load_audio_data, attach_audio
from unified_personality_engine import animate_personality
from unified_animation_engine import prepare_gesture_rig
from natural_gesture_engine import NaturalGestureEngine
from personality_reaction_engine import PersonalityReactionEngine

TOLERANCE = 0.0001

started = time.perf_counter()

manifest, timeline, cues, audio_path = load_audio_data("test")

total = manifest["total_frames"]
fps = manifest["fps"]

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

results = []

for path in templates:

    profile = load_profile(path.stem)

    for speaker in ("A", "B"):

        bpy.ops.wm.open_mainfile(filepath=str(path))

        scene = bpy.context.scene

        rig = build_controllers(scene)
        face = build_face(scene, rig)
        mouth_rig = build_mouth(scene, rig)

        reference = NaturalGestureEngine(
            prepare_gesture_rig(rig),
            profile
        )

        story = {
            "dialogue": [
                {
                    "speaker": line["speaker"],
                    "emotion": line.get("emotion", "neutral")
                }
                for line in timeline
            ]
        }

        reactions = PersonalityReactionEngine(
            profile,
            speaker,
            story,
            timeline
        )

        expected = {}

        # Calculate expected natural rotations before animation.

        for frame in range(1, total + 1):

            t = (frame - 1) / fps

            state = reactions.evaluate(t)

            reference.apply("idle", t)

            idle = {
                obj.name: tuple(obj.rotation_euler)
                for obj in reference.controls
            }

            if state["role"] != "idle":

                gesture = (
                    "talking"
                    if state["motion"] == "neutral"
                    else state["motion"]
                )

                reference.apply(
                    gesture,
                    state["local_time"]
                )

                weight = state["weight"]

                expected[frame] = {
                    obj.name: tuple(
                        a * (1.0 - weight) + b * weight
                        for a, b in zip(
                            idle[obj.name],
                            obj.rotation_euler
                        )
                    )
                    for obj in reference.controls
                }

            else:

                expected[frame] = idle

        # Restore original geometry before animation.

        reference.resting.reset()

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
            natural_pose=True
        )

        attach_audio(
            scene,
            audio_path,
            total
        )

        assert stats["natural_pose"] is True
        assert scene["natural_pose_animation"]

        assert stats["head_keyframes"] == total
        assert stats["gesture_keyframes"] == total * 6
        assert stats["facial_frames"] == total
        assert stats["mouth_checks"] == total
        assert stats["eye_checks"] == total * 2
        assert stats["brow_checks"] == total * 4
        assert stats["playback_checks"] == total * 7
        assert stats["facial_preservation_checks"] == total * 5

        assert stats["speaker_frames"] > 0
        assert stats["listener_frames"] > 0

        assert (
            stats["speaker_frames"]
            + stats["listener_frames"]
            + stats["idle_frames"]
        ) == total

        natural_checks = 0
        maximum_error = 0.0

        for frame in range(1, total + 1):

            scene.frame_set(frame)

            bpy.context.view_layer.update()

            for obj in reference.controls:

                actual = tuple(obj.rotation_euler)
                target = expected[frame][obj.name]

                assert all(
                    math.isfinite(v) for v in actual
                )

                error = max(
                    abs(a - b)
                    for a, b in zip(actual, target)
                )

                assert error <= TOLERANCE, (
                    path.stem,
                    speaker,
                    frame,
                    obj.name,
                    error
                )

                maximum_error = max(
                    maximum_error,
                    error
                )

                natural_checks += 1

        scene.frame_set(1)

        result = {
            "character": path.stem,
            "speaker": speaker,
            "personality": profile.type,
            **stats,
            "natural_pose_checks": natural_checks,
            "maximum_natural_error": maximum_error,
            "status": "passed"
        }

        results.append(result)

        print("\nCHARACTER:", path.stem)
        print("SPEAKER:", speaker)
        print("NATURAL POSE CHECKS:", natural_checks)
        print("MAXIMUM ERROR:", maximum_error)
        print("STATUS: PASSED")

summary = {
    "characters": len(templates),
    "total_tests": len(results),
    "passed": len(results),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

for key in (
    "frames",
    "head_keyframes",
    "gesture_keyframes",
    "facial_frames",
    "facial_preservation_checks",
    "playback_checks",
    "mouth_checks",
    "eye_checks",
    "brow_checks",
    "natural_pose_checks"
):

    summary[key] = sum(r[key] for r in results)

summary["maximum_natural_error"] = max(
    r["maximum_natural_error"]
    for r in results
)

output = ROOT / "outputs/natural_pose"
output.mkdir(parents=True, exist_ok=True)

report = output / "unified_natural_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("UNIFIED NATURAL ANIMATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE UNIFIED NATURAL SUCCESS")

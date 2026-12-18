import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    arrange_line
)

from multi_character_personality_engine import (
    animate_multi_character
)

from multi_character_audio_engine import (
    validate_shared_timeline,
    attach_shared_audio,
    verify_shared_playback,
    get_audio_strips
)

from adaptive_collision_engine import (
    arrange_animation_safe,
    verify_animation_spacing
)

from dialogue_sync_engine import load_audio_data


started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("multi_test")
)

characters = (
    ("A", "gamer_01"),
    ("B", "doctor_01"),
    ("C", "student_01")
)

actors = []

for actor_id, character_id in characters:

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(scene, actor)

    actors.append(actor)

arrange_line(
    actors,
    gap=1.0
)

audio_stats = validate_shared_timeline(
    actors,
    manifest,
    timeline,
    cues,
    audio_path
)

print("STAGE 1: NATURAL MULTI CHARACTER ANIMATION")

animation = animate_multi_character(
    scene,
    actors,
    manifest,
    timeline,
    cues,
    natural_pose=True,
        smooth_transitions=True,
    natural_body_language=True
)

assert scene["natural_pose_animation"]

total = manifest["total_frames"]

assert animation["actors"] == 3
assert animation["frames"] == total
assert animation["actor_frames"] == total * 3
assert animation["failed"] == 0

assert animation["natural_body_language"]

assert animation["torso_keyframes"] == total * 3

for actor_id, stats in animation["actor_statistics"].items():

    assert stats["natural_body_language"]

    assert stats["torso_keyframes"] == total

    assert stats["gesture_keyframes"] == total * 6

    assert stats["head_keyframes"] == total

    assert stats["mouth_checks"] == total

    assert stats["transition_statistics"]["smoothed_controllers"] == 7

    assert stats["maximum_playback_error"] <= 0.0001

    print("INTEGRATED ACTOR PASSED:", actor_id)


print("STAGE 2: COLLISION VERIFICATION")

before = verify_animation_spacing(
    scene,
    actors
)

layout = arrange_animation_safe(
    scene,
    actors,
    safety_gap=0.25
)

after = verify_animation_spacing(
    scene,
    actors
)

assert after["collision_frames"] == 0
assert after["minimum_horizontal_gap"] >= 0.2499

print("STAGE 3: SHARED AUDIO SYNCHRONIZATION")

attach_shared_audio(
    scene,
    manifest,
    audio_path
)

sync = verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

assert len(get_audio_strips(scene)) == 1

assert (
    sync["speaking_checks"]
    + sync["silence_checks"]
) == total * 3

assert sync["maximum_sync_error"] <= 0.0001

print("STAGE 4: CONTROLLER VERIFICATION")

names = [
    obj.name
    for actor in actors
    for obj in actor["controllers"]
]

assert len(names) == 48
assert len(set(names)) == 48

scene.frame_set(1)

summary = {
    "actors": len(actors),
    "natural_pose": True,
    "frames": total,
    "actor_frames": total * len(actors),
    "controllers": len(names),
    "audio_tracks": len(get_audio_strips(scene)),
    "speaking_checks": sync["speaking_checks"],
    "silence_checks": sync["silence_checks"],
    "isolation_checks": animation["isolation_checks"],
    "playback_checks": animation["playback_checks"],
    "collision_frames_before": before["collision_frames"],
    "collision_frames_after": after["collision_frames"],
    "collision_pair_checks": after["pair_checks"],
    "minimum_safe_gap": after["minimum_horizontal_gap"],
    "maximum_sync_error": sync["maximum_sync_error"],
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

output = ROOT / "outputs/body_language/full_body/final_preservation"

output.mkdir(parents=True, exist_ok=True)

report = output / "active_speaker_baseline_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "animation": animation,
        "audio": audio_stats,
        "synchronization": sync,
        "layout": layout
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER NATURAL ANIMATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE MULTI CHARACTER BODY LANGUAGE SUCCESS")

from multi_character_gaze_engine import (
    animate_multi_character_gaze
)

print("\n" + "=" * 60)
print("STAGE 5: MULTI CHARACTER GAZE")
print("=" * 60)

from multi_character_listener_engine import animate_multi_character_listeners

listener_stats = animate_multi_character_listeners(
    scene, actors, manifest, timeline
)

assert listener_stats["failed"] == 0
assert listener_stats["changed_frames"] > 0
assert listener_stats["maximum_error"] <= 0.0001

arrange_animation_safe(scene, actors, safety_gap=0.25)

spacing = verify_animation_spacing(scene, actors)

assert spacing["collision_frames"] == 0
assert spacing["minimum_horizontal_gap"] >= 0.2499

listener_stats["collision_frames"] = spacing["collision_frames"]
listener_stats["minimum_safe_gap"] = spacing["minimum_horizontal_gap"]

from multi_character_pelvis_engine import (
    animate_multi_character_pelvis
)

print("=" * 60)
print("STAGE: MULTI CHARACTER PELVIS ANIMATION")
print("=" * 60)

pelvis_stats = animate_multi_character_pelvis(
    scene, actors, manifest, timeline
)

assert pelvis_stats["failed"] == 0
assert pelvis_stats["actors"] == 3
assert pelvis_stats["actor_frames"] == total * 3
assert pelvis_stats["pelvis_keyframes"] == total * 6
assert pelvis_stats["playback_checks"] == total * 6
assert pelvis_stats["changed_frames"] > 0
assert pelvis_stats["maximum_foot_error"] <= 0.0001

for role in ("speaker", "listener", "idle"):

    key = f"{role}_frames"

    assert pelvis_stats[key] == listener_stats[key]

arrange_animation_safe(
    scene, actors, safety_gap=0.25
)

pelvis_spacing = verify_animation_spacing(
    scene, actors
)

assert pelvis_spacing["collision_frames"] == 0
assert pelvis_spacing["minimum_horizontal_gap"] >= 0.2499


from multi_character_idle_engine import (
    animate_multi_character_idle
)

print("=" * 60)
print("STAGE: MULTI CHARACTER IDLE ANIMATION")
print("=" * 60)

coordination_data = {}

idle_stats = animate_multi_character_idle(
    scene,
    actors,
    manifest,
    timeline,
    coordination_data=coordination_data
)

assert idle_stats["coordination_records"] == total * len(actors)

assert idle_stats["failed"] == 0
assert idle_stats["actors"] == 3
assert idle_stats["actor_frames"] == total * 3
assert idle_stats["idle_keyframes"] == total * 12
assert idle_stats["playback_checks"] == total * 12
assert idle_stats["breathing_checks"] == total * 3
assert idle_stats["rotation_checks"] == total * 27
assert idle_stats["changed_frames"] > 0
assert idle_stats["maximum_error"] <= 0.0001
assert idle_stats["maximum_foot_error"] <= 0.0001

for role in ("speaker", "listener", "idle"):

    key = f"{role}_frames"

    assert idle_stats[key] == listener_stats[key]

arrange_animation_safe(
    scene, actors, safety_gap=0.25
)

idle_spacing = verify_animation_spacing(
    scene, actors
)

assert idle_spacing["collision_frames"] == 0
assert idle_spacing["minimum_horizontal_gap"] >= 0.2499


from body_language_engine import BodyLanguageEngine

PRESERVATION_TOLERANCE = 0.0001


def matrix_values(matrix):

    return tuple(
        value
        for row in matrix
        for value in row
    )


def capture_preservation():

    snapshots = {}

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            rig = actor["rig"]
            root = rig["root"]

            lower_body = {
                name: obj
                for name, obj in actor["objects"].items()
                if BodyLanguageEngine.classify(name)
                == "lower_body"
            }

            assert lower_body
            assert len(rig["arms"]) == 2

            root_inverse = root.matrix_world.inverted()

            snapshots[(frame, actor["actor_id"])] = {

                "breathing": tuple(
                    rig["torso"].location
                ),

                "shoulders": {
                    obj.name: tuple(obj.rotation_euler)
                    for obj in rig["arms"].values()
                },

                "feet_world": {
                    name: matrix_values(obj.matrix_world)
                    for name, obj in lower_body.items()
                },

                "feet_relative": {
                    name: matrix_values(
                        root_inverse @ obj.matrix_world
                    )
                    for name, obj in lower_body.items()
                },

                "root_world": matrix_values(
                    root.matrix_world
                ),

                "root_rotation": tuple(
                    root.rotation_euler
                ),

                "root_scale": tuple(root.scale),

                "pelvis": matrix_values(
                    rig["pelvis"].matrix_basis
                ),

                "protected": {
                    obj.name: matrix_values(obj.matrix_basis)
                    for obj in actor["controllers"]
                    if obj not in (
                        root,
                        rig["head"],
                        rig["torso"]
                    )
                }
            }

    scene.frame_set(1)
    bpy.context.view_layer.update()

    return snapshots


print("FINAL PRESERVATION: BASELINE CAPTURE")

preservation_before = capture_preservation()


from multi_character_coordinated_engine import (
    animate_multi_character_coordinated
)

print("=" * 60)
print("STAGE: CONTEXT AWARE ORIENTATION")
print("=" * 60)

orientation_stats = animate_multi_character_coordinated(
    scene,
    actors,
    manifest,
    timeline,
    coordination_data
)

assert scene["coordinated_orientation"]

assert orientation_stats["coordinated_orientation"]

assert orientation_stats["coordination_checks"] == total * len(actors)

assert orientation_stats["idle_preservation_checks"] == total * len(actors) * 3

assert orientation_stats["rotation_limit_checks"] == total * len(actors) * 3

assert orientation_stats["composition_checks"] == total * len(actors) * 3

assert orientation_stats["quaternion_checks"] == total * len(actors)

assert orientation_stats["maximum_composition_error"] <= 0.0001

assert orientation_stats["failed"] == 0

assert orientation_stats["actors"] == 3

assert orientation_stats["actor_frames"] == total * 3

assert orientation_stats["orientation_keyframes"] == total * 6

assert orientation_stats["playback_checks"] == total * 6

assert orientation_stats["changed_frames"] > 0

assert orientation_stats["maximum_error"] <= 0.0001

for role in ("speaker", "listener", "idle"):

    key = f"{role}_frames"

    assert orientation_stats[key] == listener_stats[key]

arrange_animation_safe(
    scene,
    actors,
    safety_gap=0.25
)

orientation_spacing = verify_animation_spacing(
    scene,
    actors
)

assert orientation_spacing["collision_frames"] == 0

assert orientation_spacing["minimum_horizontal_gap"] >= 0.2499

orientation_stats["collision_frames"] = (
    orientation_spacing["collision_frames"]
)

orientation_stats["minimum_safe_gap"] = (
    orientation_spacing["minimum_horizontal_gap"]
)

print("=" * 60)
print("MULTI CHARACTER ORIENTATION SUMMARY")
print("=" * 60)

for key, value in orientation_stats.items():

    print(key.upper(), ":", value)

print("TOONFORGE MULTI CHARACTER ORIENTATION SUCCESS")
gaze_stats = animate_multi_character_gaze(
    scene,
    actors,
    manifest,
    timeline,
    active_speaker_awareness=True
)

assert scene["active_speaker_awareness"]

assert gaze_stats["active_speaker_awareness"]

assert gaze_stats["attention_checks"] == total * 3

assert gaze_stats["maximum_attention_speed"] <= 120.5

for role in ("speaker", "listener", "idle"):

    key = f"{role}_frames"

    assert gaze_stats[key] == listener_stats[key]

assert gaze_stats["actors"] == 3

assert gaze_stats["gaze_controllers"] == 6

assert gaze_stats["gaze_keyframes"] == total * 6

assert gaze_stats["playback_checks"] == total * 6

assert gaze_stats["envelope_checks"] == total * 6

assert gaze_stats["failed"] == 0

names = [
    obj.name
    for actor in actors
    for obj in actor["controllers"]
]

assert len(names) == 54
assert len(set(names)) == 54

print("STAGE 6A: FINAL COLLISION VERIFICATION")

final_spacing = verify_animation_spacing(
    scene,
    actors
)

assert final_spacing["collision_frames"] == 0

assert final_spacing["minimum_horizontal_gap"] >= 0.2499

orientation_stats["final_collision_frames"] = (
    final_spacing["collision_frames"]
)

orientation_stats["final_minimum_safe_gap"] = (
    final_spacing["minimum_horizontal_gap"]
)

orientation_stats["final_collision_pair_checks"] = (
    final_spacing["pair_checks"]
)

orientation_report = output / "final_orientation_report.json"

orientation_report.write_text(
    json.dumps(orientation_stats, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("FINAL ORIENTATION VALIDATION SUMMARY")
print("=" * 60)

for key, value in orientation_stats.items():
    print(key.upper(), ":", value)

print("REPORT:", orientation_report)

print("TOONFORGE FINAL ORIENTATION SUCCESS")

print("STAGE 6: FINAL AUDIO VERIFICATION")

final_sync = verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

assert final_sync["maximum_sync_error"] <= 0.0001

assert len(get_audio_strips(scene)) == 1

gaze_stats["total_controllers"] = len(names)

gaze_stats["maximum_sync_error"] = (
    final_sync["maximum_sync_error"]
)

output = ROOT / "outputs/body_language/full_body/final_preservation"

output.mkdir(parents=True, exist_ok=True)

report = output / "active_speaker_gaze_report.json"

report.write_text(
    json.dumps(gaze_stats, indent=4),
    encoding="utf-8"
)

scene.frame_set(1)

preview = output / "final_coordination_preservation_preview.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(preview)
)

print("\n" + "=" * 60)
print("MULTI CHARACTER GAZE SUMMARY")
print("=" * 60)

for key, value in gaze_stats.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("PREVIEW:", preview)
print("TOONFORGE MULTI CHARACTER GAZE SUCCESS")



listener_stats["gaze"] = gaze_stats
listener_stats["final_sync_error"] = final_sync["maximum_sync_error"]

report = output / "active_speaker_integration_report.json"

report.write_text(
    json.dumps(listener_stats, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("FINAL ACTIVE SPEAKER INTEGRATION SUMMARY")
print("=" * 60)

for key, value in listener_stats.items():
    if key != "gaze":
        print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE ACTIVE SPEAKER INTEGRATION SUCCESS")




assert scene["multi_character_pelvis"]
assert scene["context_aware_orientation"]
assert scene["active_speaker_awareness"]

pelvis_stats["collision_frames"] = (
    final_spacing["collision_frames"]
)

pelvis_stats["minimum_safe_gap"] = (
    final_spacing["minimum_horizontal_gap"]
)

pelvis_stats["maximum_sync_error"] = (
    final_sync["maximum_sync_error"]
)

pelvis_stats["total_controllers"] = len(names)

pelvis_stats["execution_time"] = round(
    time.perf_counter() - started, 4
)

report = output / "multi_character_pelvis_report.json"

report.write_text(
    json.dumps(pelvis_stats, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("FINAL MULTI CHARACTER PELVIS SUMMARY")
print("=" * 60)

for key, value in pelvis_stats.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE MULTI CHARACTER PELVIS SUCCESS")


assert scene["multi_character_idle"]
assert scene["multi_character_pelvis"]
assert scene["context_aware_orientation"]
assert scene["active_speaker_awareness"]

idle_stats["collision_frames"] = (
    final_spacing["collision_frames"]
)

idle_stats["minimum_safe_gap"] = (
    final_spacing["minimum_horizontal_gap"]
)

idle_stats["maximum_sync_error"] = (
    final_sync["maximum_sync_error"]
)

idle_stats["total_controllers"] = len(names)

idle_stats["execution_time"] = round(
    time.perf_counter() - started, 4
)

report = output / "multi_character_idle_report.json"

report.write_text(
    json.dumps(idle_stats, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("FINAL MULTI CHARACTER IDLE SUMMARY")
print("=" * 60)

for key, value in idle_stats.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE MULTI CHARACTER IDLE SUCCESS")


print("=" * 60)
print("FULL BODY COORDINATION FINAL VERIFICATION")
print("=" * 60)

assert scene["natural_pose_animation"]
assert scene["multi_character_pelvis"]
assert scene["multi_character_idle"]
assert scene["context_aware_orientation"]
assert scene["coordinated_orientation"]
assert scene["active_speaker_awareness"]

assert final_spacing["collision_frames"] == 0
assert final_spacing["minimum_horizontal_gap"] >= 0.2499

assert final_sync["maximum_sync_error"] <= 0.0001

assert len(names) == 54
assert len(set(names)) == 54

assert len(get_audio_strips(scene)) == 1

summary = {
    "actors": len(actors),

    "frames": total,

    "actor_frames": total * len(actors),

    "coordination_records":
        idle_stats["coordination_records"],

    "coordination_checks":
        orientation_stats["coordination_checks"],

    "idle_preservation_checks":
        orientation_stats["idle_preservation_checks"],

    "rotation_limit_checks":
        orientation_stats["rotation_limit_checks"],

    "composition_checks":
        orientation_stats["composition_checks"],

    "quaternion_checks":
        orientation_stats["quaternion_checks"],

    "clamped_axes":
        orientation_stats["clamped_axes"],

    "clipped_idle_axes":
        orientation_stats["clipped_idle_axes"],

    "protected_checks":
        orientation_stats["protected_checks"],

    "playback_checks":
        orientation_stats["playback_checks"],

    "maximum_composition_error":
        orientation_stats["maximum_composition_error"],

    "maximum_orientation_error":
        orientation_stats["maximum_error"],

    "collision_frames":
        final_spacing["collision_frames"],

    "minimum_safe_gap":
        final_spacing["minimum_horizontal_gap"],

    "maximum_sync_error":
        final_sync["maximum_sync_error"],

    "total_controllers": len(names),

    "audio_tracks": len(get_audio_strips(scene)),

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

report = output / "full_body_coordination_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "base_animation": animation,
        "listener": listener_stats,
        "pelvis": pelvis_stats,
        "idle": idle_stats,
        "orientation": orientation_stats,
        "gaze": gaze_stats
    }, indent=4),
    encoding="utf-8"
)

scene.frame_set(1)

print("=" * 60)
print("FULL BODY COORDINATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("PREVIEW:", preview)

print("TOONFORGE FULL BODY COORDINATION SUCCESS")


print("=" * 60)
print("FINAL ANIMATION PRESERVATION VERIFICATION")
print("=" * 60)

preservation_after = capture_preservation()

counts = {
    "actors": len(actors),
    "frames": total,
    "actor_frames": total * len(actors),
    "breathing_preservation_checks": 0,
    "shoulder_preservation_checks": 0,
    "foot_relative_checks": 0,
    "foot_world_checks": 0,
    "root_rotation_checks": 0,
    "root_scale_checks": 0,
    "pelvis_preservation_checks": 0,
    "protected_controller_checks": 0,
    "stationary_foot_checks": 0
}

maximum_errors = {}


def verify(channel, original, actual):

    assert len(original) == len(actual)

    error = max(
        abs(a - b)
        for a, b in zip(original, actual)
    )

    assert error <= PRESERVATION_TOLERANCE, (
        f"{channel} preservation failed: {error}"
    )

    maximum_errors[channel] = max(
        maximum_errors.get(channel, 0.0),
        error
    )


assert set(preservation_before) == set(preservation_after)

for key, original in preservation_before.items():

    actual = preservation_after[key]

    verify(
        "breathing",
        original["breathing"],
        actual["breathing"]
    )

    counts["breathing_preservation_checks"] += 1

    for name, rotation in original["shoulders"].items():

        verify(
            "shoulders",
            rotation,
            actual["shoulders"][name]
        )

        counts["shoulder_preservation_checks"] += 1

    for name, matrix in original["feet_relative"].items():

        verify(
            "feet_relative",
            matrix,
            actual["feet_relative"][name]
        )

        counts["foot_relative_checks"] += 1

    # Allow intentional root translation from collision layout.

    root_delta = tuple(
        actual["root_world"][index]
        - original["root_world"][index]
        for index in (3, 7, 11)
    )

    for name, matrix in original["feet_world"].items():

        expected = list(matrix)

        for index, delta in zip((3, 7, 11), root_delta):

            expected[index] += delta

        verify(
            "feet_world",
            expected,
            actual["feet_world"][name]
        )

        counts["foot_world_checks"] += 1

    verify(
        "root_rotation",
        original["root_rotation"],
        actual["root_rotation"]
    )

    counts["root_rotation_checks"] += 1

    verify(
        "root_scale",
        original["root_scale"],
        actual["root_scale"]
    )

    counts["root_scale_checks"] += 1

    verify(
        "pelvis",
        original["pelvis"],
        actual["pelvis"]
    )

    counts["pelvis_preservation_checks"] += 1

    for name, matrix in original["protected"].items():

        verify(
            "protected_controllers",
            matrix,
            actual["protected"][name]
        )

        counts["protected_controller_checks"] += 1

    # Verify final feet remain stationary across playback.

    first_frame = preservation_after[(1, key[1])]

    for name, matrix in actual["feet_world"].items():

        verify(
            "stationary_feet",
            first_frame["feet_world"][name],
            matrix
        )

        counts["stationary_foot_checks"] += 1


assert counts["breathing_preservation_checks"] == (
    total * len(actors)
)

assert counts["shoulder_preservation_checks"] == (
    total * len(actors) * 2
)

assert counts["foot_world_checks"] > 0

assert counts["protected_controller_checks"] > 0

assert final_spacing["collision_frames"] == 0

assert final_sync["maximum_sync_error"] <= 0.0001

summary = {
    **counts,

    "maximum_errors": maximum_errors,

    "maximum_preservation_error":
        max(maximum_errors.values()),

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

report = output / "final_coordination_preservation_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

scene.frame_set(1)

print("=" * 60)
print("FINAL COORDINATION PRESERVATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE FINAL COORDINATION PRESERVATION SUCCESS")

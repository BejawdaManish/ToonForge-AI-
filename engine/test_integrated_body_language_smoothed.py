
import bpy
import sys
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    configure_camera
)

from universal_lipsync_engine import build_mouth

from personality_engine import load_profile

from dialogue_sync_engine import (
    load_audio_data,
    attach_audio,
    create_markers
)

from unified_personality_engine import (
    animate_personality
)

CHARACTER = "college_student_01"
SPEAKER = "A"

OUTPUT = ROOT / "outputs/body_language"

OUTPUT.mkdir(parents=True, exist_ok=True)

manifest, timeline, cues, audio_path = (
    load_audio_data("test")
)

template = (
    ROOT / "assets/characters/templates"
    / f"{CHARACTER}.blend"
)

bpy.ops.wm.open_mainfile(
    filepath=str(template)
)

scene = bpy.context.scene

scene.frame_set(1)

rig = build_controllers(scene)

face = build_face(scene, rig)

mouth_rig = build_mouth(scene, rig)

profile = load_profile(CHARACTER)

print("\n" + "=" * 60)
print("INTEGRATED BODY LANGUAGE SMOKE TEST")
print("=" * 60)

stats = animate_personality(
    scene,
    rig,
    face,
    mouth_rig,
    manifest,
    timeline,
    cues,
    SPEAKER,
    profile,
    natural_pose=True,
    smooth_transitions=True,
    natural_body_language=True
)

total = manifest["total_frames"]

assert stats["natural_body_language"] is True
assert stats["smooth_transitions"] is True
assert stats["transition_statistics"]["smoothed_controllers"] == 7
assert stats["transition_statistics"]["smoothed_samples"] > 0

assert stats["frames"] == total

assert stats["head_keyframes"] == total

assert stats["gesture_keyframes"] == total * 6

assert stats["torso_keyframes"] == total

assert stats["mouth_checks"] == total

assert stats["facial_frames"] == total

assert stats["maximum_playback_error"] <= 0.0001

controls = [
    *rig["arms"].values(),
    *rig["elbows"].values(),
    *rig["hands"].values(),
    rig["torso"]
]

tracks = {
    obj.name: []
    for obj in controls
}

root_positions = []

for frame in range(1, total + 1):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    root_positions.append(
        tuple(rig["root"].location)
    )

    for obj in controls:

        rotation = tuple(obj.rotation_euler)

        assert all(
            math.isfinite(v)
            for v in rotation
        )

        tracks[obj.name].append(rotation)

moving_controls = 0

print("\nCONTROLLER MOVEMENT ANALYSIS")

for name, samples in tracks.items():

    ranges = [
        max(p[axis] for p in samples)
        - min(p[axis] for p in samples)
        for axis in range(3)
    ]

    maximum = max(ranges)

    moving = maximum > 0.0001

    if moving:
        moving_controls += 1

    print(
        name,
        "| MOVEMENT:",
        round(math.degrees(maximum), 4),
        "degrees",
        "|",
        "ACTIVE" if moving else "STATIC"
    )

assert moving_controls > 0

torso_samples = tracks[rig["torso"].name]

torso_motion = max(
    max(p[axis] for p in torso_samples)
    - min(p[axis] for p in torso_samples)
    for axis in range(3)
)

assert torso_motion > 0.0001

assert all(
    max(
        abs(a - b)
        for a, b in zip(
            position, root_positions[0]
        )
    ) < 0.0001
    for position in root_positions
)

attach_audio(
    scene,
    audio_path,
    total
)

create_markers(
    scene,
    timeline,
    manifest["fps"]
)

configure_camera(scene)

scene.frame_set(1)

destination = (
    OUTPUT / "integrated_body_language_smoothed.blend"
)

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("\n" + "=" * 60)
print("INTEGRATED BODY LANGUAGE SUMMARY")
print("=" * 60)

print("CHARACTER:", CHARACTER)
print("PERSONALITY:", profile.type)
print("TOTAL FRAMES:", total)
print("HEAD KEYFRAMES:", stats["head_keyframes"])
print("GESTURE KEYFRAMES:", stats["gesture_keyframes"])
print("TORSO KEYFRAMES:", stats["torso_keyframes"])
print("MOUTH CHECKS:", stats["mouth_checks"])
print("MOVING CONTROLLERS:", moving_controls)
print("TOTAL CONTROLLERS:", len(controls))
print("TORSO MOVEMENT: PASSED")
print("ROOT PRESERVATION: PASSED")
print("FACIAL PRESERVATION: PASSED")
print("PLAYBACK VERIFICATION: PASSED")
print("MAXIMUM ERROR:", stats["maximum_playback_error"])
print("SAVED:", destination)
print("FAILED: 0")

print("TOONFORGE INTEGRATED BODY LANGUAGE SUCCESS")

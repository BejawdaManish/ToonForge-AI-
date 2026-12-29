
import bpy
import sys
import json
import math
import wave
import argparse

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    configure_camera,
    smoothstep
)

from universal_lipsync_engine import (
    build_mouth,
    apply_mouth
)

from mouth_shape_engine import (
    SHAPES,
    get_shape
)

ASSETS = ROOT / "assets/characters/templates"
AUDIO = ROOT / "outputs/universal_audio"
OUTPUT = ROOT / "outputs/dialogue_sync"

TRANSITION_TIME = 0.015


# =====================================
# LOAD AUDIO DATA
# =====================================

def load_audio_data(mode):

    folder = AUDIO / mode

    manifest = json.loads(
        (folder / "audio_manifest.json").read_text(
            encoding="utf-8-sig"
        )
    )

    timeline = json.loads(
        (folder / manifest["timeline"]).read_text(
            encoding="utf-8-sig"
        )
    )

    cue_data = json.loads(
        (folder / manifest["mouth_cues"]).read_text(
            encoding="utf-8-sig"
        )
    )

    audio_path = folder / manifest["audio"]

    if not audio_path.is_file():
        raise FileNotFoundError(audio_path)

    fps = manifest["fps"]
    total = manifest["total_frames"]
    duration = manifest["duration"]

    if fps != 30 or total <= 0:
        raise RuntimeError("Invalid animation settings")

    with wave.open(str(audio_path), "rb") as wav:

        actual_duration = (
            wav.getnframes() / wav.getframerate()
        )

    if abs(actual_duration - duration) > 0.001:
        raise RuntimeError("Audio duration mismatch")

    if abs(total / fps - duration) > 0.001:
        raise RuntimeError("Frame duration mismatch")

    cues = cue_data["mouthCues"]

    if len(cues) != manifest["total_cues"]:
        raise RuntimeError("Cue count mismatch")

    if len(timeline) != manifest["total_lines"]:
        raise RuntimeError("Timeline count mismatch")

    previous_end = 0.0

    for cue in cues:

        start = float(cue["start"])
        end = float(cue["end"])

        if not (
            math.isfinite(start)
            and math.isfinite(end)
            and 0 <= start < end <= duration + 0.001
        ):
            raise RuntimeError("Invalid cue timing")

        if start < previous_end - 0.001:
            raise RuntimeError("Overlapping cues")

        if cue["value"] not in SHAPES:
            raise RuntimeError("Unknown mouth shape")

        index = cue["line_index"]

        if not 0 <= index < len(timeline):
            raise RuntimeError("Invalid dialogue index")

        line = timeline[index]

        if cue["speaker"] != line["speaker"]:
            raise RuntimeError("Speaker mismatch")

        if (
            start < line["start"] - 0.001
            or end > line["end"] + 0.001
        ):
            raise RuntimeError("Cue outside dialogue")

        previous_end = end

    print("AUDIO DATA VALIDATION: PASSED")

    return manifest, timeline, cues, audio_path


# =====================================
# SPEAKER-SPECIFIC MOUTH POSES
# =====================================

def get_speaker_pose(
    cues,
    speaker,
    time,
    adaptive=False
):

    if adaptive:

        from adaptive_dialogue_pose_engine import (
            AdaptiveDialoguePoseEngine
        )

        return AdaptiveDialoguePoseEngine.evaluate(
            cues,
            speaker,
            time,
            get_shape
        )


    for index, cue in enumerate(cues):

        if cue["speaker"] != speaker:
            continue

        start = float(cue["start"])
        end = float(cue["end"])

        if not start <= time < end:
            continue

        current = get_shape(cue["value"])

        # Preserve the resting mouth during silence.
        if cue["value"] == "X":
            return current

        previous = get_shape("X")
        following = get_shape("X")

        if index > 0:

            prev = cues[index - 1]

            if (
                prev["speaker"] == speaker
                and prev["line_index"] == cue["line_index"]
                and abs(prev["end"] - start) < 0.001
            ):
                previous = get_shape(prev["value"])

        if index + 1 < len(cues):

            nxt = cues[index + 1]

            if (
                nxt["speaker"] == speaker
                and nxt["line_index"] == cue["line_index"]
                and abs(nxt["start"] - end) < 0.001
            ):
                following = get_shape(nxt["value"])

        transition = min(
            TRANSITION_TIME,
            (end - start) / 2
        )

        # Blend adjacent shapes around cue boundaries.

        if time - start < transition:

            weight = smoothstep(
                0.5 + 0.5 * (time - start) / transition
            )

            return tuple(
                a + (b - a) * weight
                for a, b in zip(previous, current)
            )

        if end - time < transition:

            weight = smoothstep(
                0.5 * (1 - (end - time) / transition)
            )

            return tuple(
                a + (b - a) * weight
                for a, b in zip(current, following)
            )

        return current

    # Silent speaker.
    return get_shape("X")


# =====================================
# GENERATE ANIMATION
# =====================================

def animate_dialogue(
    scene,
    mouth_rig,
    manifest,
    timeline,
    cues,
    speaker
):

    fps = manifest["fps"]
    total = manifest["total_frames"]

    if not isinstance(speaker, str) or not speaker.strip():
        raise ValueError("Invalid actor identifier")

    if speaker not in manifest["speakers"]:

        if any(line["speaker"] == speaker for line in timeline):
            raise ValueError(
                f"Unregistered speaking actor: {speaker}"
            )

        if any(cue["speaker"] == speaker for cue in cues):
            raise ValueError(
                f"Unexpected mouth cues for silent actor: {speaker}"
            )

    scene.frame_start = 1
    scene.frame_end = total

    scene.render.fps = fps
    scene.render.fps_base = 1

    controller = mouth_rig["controller"]

    speaking_frames = 0
    silent_frames = 0
    keyframes = 0

    rest = get_shape("X")

    for frame in range(1, total + 1):

        time = (frame - 1) / fps

        pose = get_speaker_pose(
            cues,
            speaker,
            time
        )

        speaking = any(
            line["speaker"] == speaker
            and line["start"] <= time < line["end"]
            for line in timeline
        )

        if speaking:

            speaking_frames += 1

        else:

            silent_frames += 1

            if pose != rest:
                raise RuntimeError(
                    f"Listener mouth movement at {frame}"
                )

        apply_mouth(
            mouth_rig,
            pose[0],
            pose[1]
        )

        success = controller.keyframe_insert(
            data_path="scale",
            frame=frame
        )

        if not success:
            raise RuntimeError("Keyframe insertion failed")

        keyframes += 1

    scene.frame_set(1)

    print("SPEAKER:", speaker)
    print("SPEAKING FRAMES:", speaking_frames)
    print("SILENT FRAMES:", silent_frames)
    print("MOUTH KEYFRAMES:", keyframes)
    print("LISTENER SILENCE: PASSED")

    # Verify saved animation at every frame.

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        expected = get_speaker_pose(
            cues,
            speaker,
            (frame - 1) / fps
        )

        actual = controller.scale

        if (
            abs(actual.x - expected[0]) > 0.0001
            or abs(actual.z - expected[1]) > 0.0001
        ):
            raise RuntimeError(
                f"Animation verification failed: {frame}"
            )

    scene.frame_set(1)

    print("KEYFRAME VERIFICATION: PASSED")


# =====================================
# ATTACH CONVERSATION AUDIO
# =====================================

def attach_audio(scene, audio_path, total_frames):

    editor = scene.sequence_editor_create()

    strips = getattr(editor, "strips", None)

    if strips is None:
        strips = editor.sequences

    for strip in list(strips):

        if strip.name == "ToonForge_Conversation":
            strips.remove(strip)

    sound = strips.new_sound(
        name="ToonForge_Conversation",
        filepath=str(audio_path),
        channel=1,
        frame_start=1
    )

    if abs(sound.frame_final_duration - total_frames) > 1:
        raise RuntimeError("Audio strip duration mismatch")

    scene.sync_mode = "AUDIO_SYNC"

    # Keep the 3D camera visible during rendering.
    scene.render.use_sequencer = False

    print("CONVERSATION AUDIO ATTACHED")
    print("AUDIO STRIP FRAMES:", sound.frame_final_duration)


# =====================================
# TIMELINE MARKERS
# =====================================

def create_markers(scene, timeline, fps):

    scene.timeline_markers.clear()

    for line in timeline:

        frame = round(line["start"] * fps) + 1

        scene.timeline_markers.new(
            f"Speaker {line['speaker']}",
            frame=frame
        )


# =====================================
# MAIN
# =====================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--character",
        required=True
    )

    parser.add_argument(
        "--speaker",
        choices=["A", "B"],
        required=True
    )

    parser.add_argument(
        "--mode",
        choices=["test", "story"],
        default="test"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    manifest, timeline, cues, audio_path = (
        load_audio_data(args.mode)
    )

    character = ASSETS / f"{args.character}.blend"

    if not character.is_file():
        raise FileNotFoundError(character)

    bpy.ops.wm.open_mainfile(
        filepath=str(character)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    animate_dialogue(
        scene,
        mouth_rig,
        manifest,
        timeline,
        cues,
        args.speaker
    )

    attach_audio(
        scene,
        audio_path,
        manifest["total_frames"]
    )

    create_markers(
        scene,
        timeline,
        manifest["fps"]
    )

    configure_camera(scene)

    scene["dialogue_speaker"] = args.speaker
    scene["dialogue_sync"] = True

    scene.frame_set(1)

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = OUTPUT / (
        f"{args.character}_{args.speaker}_{args.mode}.blend"
    )

    bpy.context.preferences.filepaths.save_version = 0

    bpy.ops.wm.save_as_mainfile(
        filepath=str(destination)
    )

    print("\n" + "=" * 50)
    print("TOONFORGE DIALOGUE SYNC SUMMARY")
    print("=" * 50)

    print("CHARACTER:", args.character)
    print("SPEAKER:", args.speaker)
    print("TOTAL FRAMES:", manifest["total_frames"])
    print("DURATION:", manifest["duration"])
    print("SAVED:", destination)

    print("TOONFORGE DIALOGUE SYNC SUCCESS")


if __name__ == "__main__":

    main()

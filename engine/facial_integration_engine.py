
import bpy
import sys
import argparse

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    EMOTIONS,
    build_face,
    apply_expression,
    blink_at,
    insert_face_keyframes,
    configure_camera,
    smoothstep,
    blend
)

from universal_lipsync_engine import build_mouth

from dialogue_sync_engine import (
    load_audio_data,
    animate_dialogue,
    get_speaker_pose,
    attach_audio,
    create_markers
)

# =====================================
# CONFIGURATION
# =====================================

ASSETS = ROOT / "assets/characters/templates"

OUTPUT = ROOT / "outputs/facial_integration"

FADE_TIME = 0.18

REACTION_DELAY = 0.15

REACTION_STRENGTH = 0.65

NEUTRAL = EMOTIONS["neutral"]

LISTENER_REACTIONS = {
    "neutral": "neutral",
    "happy": "happy",
    "angry": "surprised",
    "sad": "sad",
    "surprised": "surprised",
    "confused": "confused"
}


# =====================================
# EMOTION SELECTION
# =====================================

def get_expression(timeline, speaker, time):

    for line in timeline:

        start = float(line["start"])
        end = float(line["end"])

        emotion = str(
            line.get("emotion", "neutral")
        ).lower()

        if emotion not in EMOTIONS:

            emotion = "neutral"

        speaking = line["speaker"] == speaker

        if speaking:

            strength = 1.0

            role = "speaker"

        else:

            start += REACTION_DELAY

            emotion = LISTENER_REACTIONS.get(
                emotion,
                "neutral"
            )

            strength = REACTION_STRENGTH

            role = "listener"

        if not start <= time < end:

            continue

        fade = min(
            FADE_TIME,
            (end - start) / 2
        )

        if fade <= 0:

            continue

        fade_in = smoothstep(
            (time - start) / fade
        )

        fade_out = smoothstep(
            (end - time) / fade
        )

        weight = min(
            fade_in,
            fade_out
        ) * strength

        expression = blend(
            NEUTRAL,
            EMOTIONS[emotion],
            weight
        )

        return expression, role, emotion

    return NEUTRAL, "idle", "neutral"


# =====================================
# COMBINED FACIAL ANIMATION
# =====================================

def animate_face(
    scene,
    face,
    mouth_rig,
    manifest,
    timeline,
    cues,
    speaker
):

    fps = manifest["fps"]

    total = manifest["total_frames"]

    mouth = mouth_rig["controller"]

    speaker_frames = 0

    listener_frames = 0

    idle_frames = 0

    blink_frames = 0

    facial_frames = 0

    previous_state = None

    # Different blink timing for each speaker.

    blink_offset = (
        0.0 if speaker == "A" else 0.65
    )

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        time = (frame - 1) / fps

        expression, role, emotion = (
            get_expression(
                timeline,
                speaker,
                time
            )
        )

        blink = blink_at(
            time + blink_offset
        )

        if blink < 0.8:

            blink_frames += 1

        if role == "speaker":

            speaker_frames += 1

        elif role == "listener":

            listener_frames += 1

        else:

            idle_frames += 1

        state = (role, emotion)

        if state != previous_state:

            print(
                "FRAME:", frame,
                "| ROLE:", role,
                "| EMOTION:", emotion
            )

            previous_state = state

        # Preserve existing lip-sync animation.

        before = mouth.scale.copy()

        apply_expression(
            face,
            expression,
            blink
        )

        insert_face_keyframes(
            face,
            frame
        )

        after = mouth.scale.copy()

        if (after - before).length > 0.0001:

            raise RuntimeError(
                f"Facial animation changed mouth at {frame}"
            )

        facial_frames += 1

    scene.frame_set(1)

    print("\nFACIAL ANIMATION RESULTS")

    print("SPEAKER FRAMES:", speaker_frames)

    print("LISTENER FRAMES:", listener_frames)

    print("IDLE FRAMES:", idle_frames)

    print("BLINK FRAMES:", blink_frames)

    print("FACIAL ANIMATION FRAMES:", facial_frames)

    print("MOUTH PRESERVATION: PASSED")

    return {
        "speaker_frames": speaker_frames,
        "listener_frames": listener_frames,
        "idle_frames": idle_frames,
        "blink_frames": blink_frames,
        "facial_frames": facial_frames
    }


# =====================================
# COMBINED ANIMATION VERIFICATION
# =====================================

def verify_combined(
    scene,
    face,
    mouth_rig,
    manifest,
    timeline,
    cues,
    speaker
):

    fps = manifest["fps"]

    total = manifest["total_frames"]

    mouth = mouth_rig["controller"]

    blink_offset = (
        0.0 if speaker == "A" else 0.65
    )

    mouth_checks = 0

    eye_checks = 0

    brow_checks = 0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        time = (frame - 1) / fps

        expected_mouth = get_speaker_pose(
            cues,
            speaker,
            time
        )

        if (
            abs(mouth.scale.x - expected_mouth[0]) > 0.0001
            or abs(mouth.scale.z - expected_mouth[1]) > 0.0001
        ):

            raise RuntimeError(
                f"Mouth verification failed: {frame}"
            )

        mouth_checks += 1

        expression, role, emotion = (
            get_expression(
                timeline,
                speaker,
                time
            )
        )

        blink = blink_at(
            time + blink_offset
        )

        expected_eye = max(
            0.05,
            expression[0] * blink
        )

        for index, side in enumerate(
            ["Left", "Right"]
        ):

            eye = face["eyes"][side]["controller"]

            if abs(
                eye.scale.z - expected_eye
            ) > 0.0001:

                raise RuntimeError(
                    f"Eye verification failed: {side}, {frame}"
                )

            eye_checks += 1

            import math

            brow_data = face["brows"][side]

            brow = brow_data["controller"]

            expected_rotation = math.radians(
                expression[index + 1]
            )

            expected_height = (
                brow_data["location"].z
                + expression[index + 3]
                * face["lift_scale"]
            )

            if abs(
                brow.rotation_euler.y
                - expected_rotation
            ) > 0.0001:

                raise RuntimeError(
                    f"Brow rotation failed: {side}, {frame}"
                )

            if abs(
                brow.location.z - expected_height
            ) > 0.0001:

                raise RuntimeError(
                    f"Brow height failed: {side}, {frame}"
                )

            brow_checks += 1

    scene.frame_set(1)

    print("\nCOMBINED VERIFICATION")

    print("MOUTH FRAME CHECKS:", mouth_checks)

    print("EYE FRAME CHECKS:", eye_checks)

    print("BROW FRAME CHECKS:", brow_checks)

    print("LIP SYNC PRESERVATION: PASSED")

    print("EYE ANIMATION: PASSED")

    print("EYEBROW ANIMATION: PASSED")

    print("COMBINED FACIAL VERIFICATION: PASSED")


# =====================================
# MAIN PIPELINE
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

    character = ASSETS / (
        f"{args.character}.blend"
    )

    if not character.is_file():

        raise FileNotFoundError(character)

    bpy.ops.wm.open_mainfile(
        filepath=str(character)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    # Build reusable controllers.

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    # Stage 1: Lip-sync.

    print("\nSTAGE 1: DIALOGUE ANIMATION")

    animate_dialogue(
        scene,
        mouth_rig,
        manifest,
        timeline,
        cues,
        args.speaker
    )

    # Stage 2: Facial expressions.

    print("\nSTAGE 2: FACIAL ANIMATION")

    statistics = animate_face(
        scene,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        args.speaker
    )

    # Stage 3: Combined verification.

    print("\nSTAGE 3: COMBINED VERIFICATION")

    verify_combined(
        scene,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        args.speaker
    )

    # Stage 4: Audio and camera.

    print("\nSTAGE 4: AUDIO AND CAMERA")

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

    # Closer framing for facial inspection.

    scene.camera.data.ortho_scale *= 0.75

    scene["facial_integration"] = True

    scene["dialogue_sync"] = True

    scene["dialogue_speaker"] = args.speaker

    scene.frame_set(1)

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = OUTPUT / (
        f"{args.character}_{args.speaker}_{args.mode}_facial.blend"
    )

    bpy.context.preferences.filepaths.save_version = 0

    bpy.ops.wm.save_as_mainfile(
        filepath=str(destination)
    )

    print("\n" + "=" * 55)

    print("TOONFORGE FACIAL INTEGRATION SUMMARY")

    print("=" * 55)

    print("CHARACTER:", args.character)

    print("SPEAKER:", args.speaker)

    print("TOTAL FRAMES:", manifest["total_frames"])

    print("DURATION:", manifest["duration"])

    print("FACIAL FRAMES:", statistics["facial_frames"])

    print("BLINK FRAMES:", statistics["blink_frames"])

    print("LISTENER FRAMES:", statistics["listener_frames"])

    print("SAVED:", destination)

    print("TOONFORGE FACIAL INTEGRATION SUCCESS")


if __name__ == "__main__":

    main()

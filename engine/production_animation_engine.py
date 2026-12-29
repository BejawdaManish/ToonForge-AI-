from emotional_animation_config import EmotionalAnimationConfig


import bpy
import os
from gesture_stage_audit import audit_gestures

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from multi_character_positioning_engine import (
    arrange_line,
    actor_bounds
)
from conversational_distance_engine import ConversationalDistanceEngine
from personality_engine import load_profile
from multi_character_personality_engine import animate_multi_character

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

from multi_character_listener_engine import (
    animate_multi_character_listeners
)

from multi_character_pelvis_engine import (
    animate_multi_character_pelvis
)

from multi_character_idle_engine import (
    animate_multi_character_idle
)

from multi_character_coordinated_engine import (
    animate_multi_character_coordinated
)

from multi_character_gaze_engine import (
    animate_multi_character_gaze
)

TOLERANCE = 0.0001
SAFETY_GAP = 0.25


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_spacing(
    scene,
    actors,
    rearrange=True
):

    if len(actors) == 1:
        return {
            "collision_frames": 0,
            "minimum_horizontal_gap": None,
            "requested_conversational_gap": None,
            "adaptive_repositioning": False,
            "preferred_gap_satisfied": True,
            "pair_checks": 0,
            "applicable": False
        }

    preferred_gap = max(
        [SAFETY_GAP] + [
            actor.get(
                "preferred_conversational_gap",
                SAFETY_GAP
            )
            for actor in actors
        ]
    )

    if rearrange:
        arrange_animation_safe(
            scene,
            actors,
            safety_gap=preferred_gap
        )

    result = verify_animation_spacing(
        scene, actors
    )

    require(
        result["collision_frames"] == 0,
        "Character collision detected"
    )

    require(
        result["minimum_horizontal_gap"] >= 0.2499,
        "Insufficient character spacing"
    )

    result["requested_conversational_gap"] = preferred_gap

    result["adaptive_repositioning"] = bool(rearrange)

    result["preferred_gap_satisfied"] = (
        result["minimum_horizontal_gap"]
        >= preferred_gap - 0.0001
    )

    if rearrange:

        require(
            result["preferred_gap_satisfied"],
            "Preferred conversational spacing not satisfied"
        )

    return result


def build_production_animation(
    scene,
    characters,
    manifest,
    timeline,
    cues,
    audio_path,
    locomotion_instructions=None
):

    characters = list(characters)

    require(
        len(characters) >= 1,
        "At least one character is required"
    )

    actor_ids = [
        actor_id for actor_id, _ in characters
    ]

    require(
        len(actor_ids) == len(set(actor_ids)),
        "Duplicate actor IDs"
    )

    require(
        set(manifest["speakers"]).issubset(actor_ids),
        "Cast and audio speakers do not match"
    )

    total = manifest["total_frames"]
    count = len(characters)

    scene.frame_start = 1
    scene.frame_end = total
    scene.render.fps = manifest["fps"]
    scene.render.fps_base = 1.0

    actors = []
    report = {}

    print("STAGE 1: CHARACTER INITIALIZATION")

    for actor_id, character_id in characters:

        actor = load_character(
            scene,
            actor_id,
            character_id
        )

        import os

        if os.getenv("TOONFORGE_ADVANCED_BODY") == "1":

            from full_body_assembly_engine import (
                assemble_full_body
            )

            assemble_full_body(scene, actor)

        else:

            build_actor_controllers(scene, actor)

            import os

            if os.getenv("TOONFORGE_ADVANCED_HANDS") == "1":

                from adaptive_hand_fitting_engine import (
                    initialize_actor_hands
                )

                initialize_actor_hands(scene, actor)

            if os.getenv("TOONFORGE_ADVANCED_LEGS") == "1":

                from leg_controller_engine import (
                    initialize_actor_legs
                )

                initialize_actor_legs(scene, actor)

        actors.append(actor)

        print("ACTOR READY:", actor_id, character_id)

    conversational_placement = (
        os.getenv(
            "TOONFORGE_NATURAL_CONVERSATIONAL_PLACEMENT",
            "0"
        ) == "1"
        and not locomotion_instructions
        and len(actors) > 1
    )

    conversational_distance = (
        os.getenv(
            "TOONFORGE_INTELLIGENT_CONVERSATIONAL_DISTANCE",
            "0"
        ) == "1"
        and not locomotion_instructions
        and len(actors) > 1
    )

    placement_gap = 1.0
    distance_pairs = []

    if conversational_distance:

        profiles = [
            load_profile(character_id)
            for _, character_id in characters
        ]

        heights = [
            actor_bounds(actor)["size"].z
            for actor in actors
        ]

        for index in range(len(actors) - 1):

            result = ConversationalDistanceEngine.calculate(
                profiles[index].type,
                profiles[index + 1].type,
                heights[index],
                heights[index + 1]
            )

            distance_pairs.append({
                "left_actor": actors[index]["actor_id"],
                "right_actor": actors[index + 1]["actor_id"],
                **result
            })

        placement_gap = max(
            pair["gap"] for pair in distance_pairs
        )

    arrange_line(
        actors,
        gap=placement_gap,
        conversational=conversational_placement,
        inward_yaw=35.0
    )

    report["conversational_distance"] = {
        "enabled": conversational_distance,
        "initial_gap": placement_gap,
        "pairs": distance_pairs
    }

    if conversational_distance:
        for actor in actors:
            actor["preferred_conversational_gap"] = placement_gap

    report["conversational_placement"] = {
        "enabled": conversational_placement,
        "inward_yaw": 35.0 if conversational_placement else 0.0
    }

    report["audio"] = validate_shared_timeline(
        actors,
        manifest,
        timeline,
        cues,
        audio_path
    )

    print("STAGE 2: NATURAL BODY LANGUAGE")


    from pathlib import Path
    from emotional_lipsync_config import EmotionalLipSyncConfig
    from audio_speech_intensity_engine import AudioSpeechIntensityEngine

    speech_intensity_profile = None

    if EmotionalLipSyncConfig.enabled():

        speech_path = Path(audio_path).parent / "conversation.wav"

        if not speech_path.is_file():
            raise FileNotFoundError(speech_path)

        speech_intensity_profile = AudioSpeechIntensityEngine.analyze(
            speech_path,
            fps=manifest["fps"]
        )

        if speech_intensity_profile["total_frames"] != manifest["total_frames"]:
            raise RuntimeError("Speech intensity frame mismatch")

        if speech_intensity_profile["sample_rate"] != manifest["sample_rate"]:
            raise RuntimeError("Speech intensity sample rate mismatch")

        print("SPEECH INTENSITY SOURCE:", speech_path)
        print("SPEECH INTENSITY FRAMES:", speech_intensity_profile["total_frames"])
        print("SPEECH ENERGY ANALYSIS: PASSED")

    report["animation"] = animate_multi_character(
        scene,
        actors,
        manifest,
        timeline,
        cues,
        natural_pose=True,
        smooth_transitions=True,
        natural_body_language=True,
        emotion_gestures=(
            EmotionalAnimationConfig().enabled("gestures")
        ),
        speech_intensity_profile=speech_intensity_profile
    )

    report["emotional_lipsync"] = {
        "enabled": speech_intensity_profile is not None,
        "profile_version": 1,
        "speech_intensity_analyzed": speech_intensity_profile is not None,
        "speech_intensity_frames": (
            speech_intensity_profile["total_frames"]
            if speech_intensity_profile is not None else 0
        ),
        "sample_rate": (
            speech_intensity_profile["sample_rate"]
            if speech_intensity_profile is not None else None
        ),
        "audio_source": (
            str(speech_path)
            if speech_intensity_profile is not None else None
        )
    }

    print(
        "EMOTIONAL LIP-SYNC ENABLED:",
        report["emotional_lipsync"]["enabled"]
    )

    audit_gestures(scene, actors, "01_base")

    report["base_spacing"] = verify_spacing(
        scene, actors
    )

    attach_shared_audio(
        scene, manifest, audio_path
    )

    report["initial_sync"] = verify_shared_playback(
        scene, actors, manifest, timeline, cues
    )

    print("STAGE 3: LISTENER REACTIONS")

    report["listener"] = (
        animate_multi_character_listeners(
            scene,
            actors,
            manifest,
            timeline,
            emotion_reactions=(
                EmotionalAnimationConfig().enabled("reactions")
            )
        )
    )

    audit_gestures(scene, actors, "02_listener")

    report["listener_spacing"] = verify_spacing(
        scene, actors
    )

    print("STAGE 4: PELVIS ANIMATION")

    report["pelvis"] = animate_multi_character_pelvis(
        scene, actors, manifest, timeline
    )

    audit_gestures(scene, actors, "03_pelvis")

    report["pelvis_spacing"] = verify_spacing(
        scene, actors
    )

    print("STAGE 5: PERSONALITY IDLE ANIMATION")

    coordination_data = {}

    report["idle"] = animate_multi_character_idle(
        scene,
        actors,
        manifest,
        timeline,
        coordination_data=coordination_data
    )

    require(
        report["idle"]["coordination_records"]
        == total * count,
        "Incomplete coordination records"
    )

    audit_gestures(scene, actors, "04_idle")

    report["idle_spacing"] = verify_spacing(
        scene, actors
    )

    print("STAGE 6: FULL BODY COORDINATION")

    report["orientation"] = (
        animate_multi_character_coordinated(
            scene,
            actors,
            manifest,
            timeline,
            coordination_data
        )
    )

    audit_gestures(scene, actors, "05_orientation")

    report["orientation_spacing"] = verify_spacing(
        scene, actors
    )


    if any(
        actor.get("full_body_assembled")
        for actor in actors
    ):

        from production_standing_engine import (
            animate_production_standing
        )

        print("STAGE 6B: NATURAL STANDING POSTURE")

        report["standing"] = animate_production_standing(
            scene,
            actors,
            manifest
        )

        require(
            report["standing"]["failed"] == 0,
            "Standing animation failed"
        )

    if any(
        actor.get("full_body_assembled")
        for actor in actors
    ):

        from production_weight_shift_engine import (
            animate_production_weight_shift
        )

        print("STAGE 6C: NATURAL WEIGHT SHIFTING")

        report["weight_shift"] = animate_production_weight_shift(
            scene,
            actors,
            manifest,
            timeline
        )

        require(
            report["weight_shift"]["failed"] == 0,
            "Production weight shifting failed"
        )

    if any(
        actor.get("full_body_assembled")
        for actor in actors
    ):

        from production_balance_engine import (
            animate_production_balance
        )

        print("STAGE 6D: DYNAMIC BALANCE")

        report["balance"] = animate_production_balance(
            scene,
            actors,
            manifest
        )

        require(
            report["balance"]["failed"] == 0,
            "Production balance failed"
        )

    if any(
        actor.get("full_body_assembled")
        for actor in actors
    ):

        from production_breathing_engine import (
            animate_production_breathing
        )

        print("STAGE 6E: ADVANCED BREATHING")

        report["breathing"] = animate_production_breathing(
            scene,
            actors,
            manifest,
            timeline,
            dynamic_breathing=report.get(
                "weight_shift", {}
            ).get("dynamic_breathing")
        )

        require(
            report["breathing"]["failed"] == 0,
            "Production breathing failed"
        )

    emotional_config = EmotionalAnimationConfig()

    report["emotional_animation"] = (
        emotional_config.statistics()
    )

    movement_instructions = [
        dict(item)
        for item in locomotion_instructions or []
    ]

    for item in movement_instructions:

        mode = item.get("mode", "walk")

        if mode in ("walk", "turn"):

            feature = (
                "walking" if mode == "walk"
                else "turning"
            )

            enabled = emotional_config.resolve_movement(
                feature, item
            )

            if enabled or "emotion_movement" in item:
                item["emotion_movement"] = enabled

    movement_actor_ids = [
        item["actor_id"]
        for item in movement_instructions
    ]

    for item in movement_instructions:

        if type(item.get("emotion_movement", False)) is not bool:
            raise ValueError("Invalid emotion movement flag")

    use_multi_segment_movement = (
        any(
            "mode" in item
            or item.get("emotion_movement", False)
            for item in movement_instructions
        )
        or len(movement_actor_ids)
        != len(set(movement_actor_ids))
    )

    if use_multi_segment_movement:

        from production_movement_coordinator import (
            ProductionMovementCoordinator
        )

        locomotion = ProductionMovementCoordinator(
            actors,
            manifest,
            movement_instructions,
            timeline=timeline
        )

    else:

        from production_locomotion_coordinator import (
            ProductionLocomotionCoordinator
        )

        locomotion = ProductionLocomotionCoordinator(
            actors,
            manifest,
            movement_instructions
        )

    if locomotion.walking_actors():

        print("LOCOMOTION SAFETY LAYOUT")

        arrange_animation_safe(
            scene,
            actors,
            safety_gap=SAFETY_GAP + 0.15
        )

        bpy.context.view_layer.update()

    stationary_actors = locomotion.stationary_actors()

    if any(
        actor.get("full_body_assembled")
        for actor in stationary_actors
    ):

        from production_foot_locking_engine import (
            animate_production_foot_locking
        )

        print("STAGE 6F: PHYSICAL FOOT LOCKING")

        report["foot_locking"] = animate_production_foot_locking(
            scene,
            stationary_actors,
            manifest
        )

        require(
            report["foot_locking"]["failed"] == 0,
            "Production foot locking failed"
        )

    if locomotion.walking_actors():

        if use_multi_segment_movement:

            from production_movement_engine import (
                animate_production_movement
            )

            print("STAGE 6G: PRODUCTION WALKING AND TURNING")

            report["locomotion"] = animate_production_movement(
                scene,
                actors,
                manifest,
                timeline,
                movement_instructions
            )

        else:

            from production_locomotion_engine import (
                animate_production_locomotion
            )

            print("STAGE 6G: PRODUCTION LOCOMOTION")

            report["locomotion"] = animate_production_locomotion(
                scene,
                actors,
                manifest,
                timeline,
                movement_instructions
            )

        require(
            report["locomotion"]["failed"] == 0,
            "Production locomotion failed"
        )

    if (
        use_multi_segment_movement
        and locomotion.walking_actors()
        and any(
            item.get("personality_movement", False)
            or item.get("emotion_movement", False)
            for item in movement_instructions
        )
    ):

        from production_locomotion_safety_engine import (
            correct_production_locomotion_spacing
        )

        print("STAGE 6H: LOCOMOTION SAFETY CORRECTION")

        report["locomotion_safety"] = (
            correct_production_locomotion_spacing(
                scene,
                actors,
                safety_gap=SAFETY_GAP
            )
        )

        require(
            report["locomotion_safety"]["failed"] == 0,
            "Locomotion safety correction failed"
        )

    print("STAGE 7: ACTIVE SPEAKER GAZE")

    if len(actors) > 1:
        report["gaze"] = animate_multi_character_gaze(
            scene,
            actors,
            manifest,
            timeline,
            active_speaker_awareness=True
        )
    else:
        report["gaze"] = {
            "actors": len(actors),
            "frames": total,
            "applicable": False,
            "status": "SKIPPED_SOLO",
            "failed": 0
        }

    print("STAGE 8: FINAL VERIFICATION")

    audit_gestures(scene, actors, "06_final")

    if len(actors) > 1 and locomotion.walking_actors():

        from locomotion_collision_engine import (
            verify_locomotion_spacing
        )

        report["final_spacing"] = verify_locomotion_spacing(
            scene,
            actors,
            safety_gap=SAFETY_GAP
        )

        require(
            report["final_spacing"]["collision_frames"] == 0,
            "Locomotion character collision detected"
        )

        require(
            report["final_spacing"]["minimum_horizontal_gap"] >= 0.2499,
            "Insufficient locomotion character spacing"
        )

    else:

        report["final_spacing"] = verify_spacing(
            scene,
            actors,
            rearrange=False
        )

    report["final_sync"] = verify_shared_playback(
        scene,
        actors,
        manifest,
        timeline,
        cues
    )

    for stage in (
        "animation",
        "listener",
        "pelvis",
        "idle",
        "orientation",
        "gaze"
    ):
        require(
            report[stage]["failed"] == 0,
            f"{stage} animation failed"
        )

    require(
        report["orientation"]["maximum_composition_error"]
        <= TOLERANCE,
        "Rotation composition error"
    )

    require(
        report["final_sync"]["maximum_sync_error"]
        <= TOLERANCE,
        "Audio synchronization error"
    )

    require(
        len(get_audio_strips(scene)) == 1,
        "Expected exactly one audio track"
    )

    names = [
        obj.name
        for actor in actors
        for obj in actor["controllers"]
    ]

    require(
        len(names) == len(set(names)),
        "Duplicate controller names"
    )

    report["summary"] = {
        "actors": count,
        "frames": total,
        "fps": manifest["fps"],
        "actor_frames": total * count,
        "controllers": len(names),
        "audio_tracks": len(get_audio_strips(scene)),
        "collision_frames":
            report["final_spacing"]["collision_frames"],
        "minimum_safe_gap":
            report["final_spacing"]["minimum_horizontal_gap"],
        "maximum_sync_error":
            report["final_sync"]["maximum_sync_error"],
        "failed": 0
    }

    scene.frame_set(1)
    bpy.context.view_layer.update()

    print("TOONFORGE PRODUCTION ANIMATION SUCCESS")

    return actors, report

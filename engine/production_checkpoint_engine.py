import sys
import json
import time
import shutil
import argparse
import subprocess

from production_config import ProductionConfig, ROOT

from manual_story_engine import (
    load_manual_story,
    import_manual_story
)

from production_recovery_engine import (
    STAGES,
    verify_stage,
    inspect_production,
    fingerprint
)


from speech_repair_execution_guard import (
    validate_repair_guard,
    validate_repair_plan
)


def stage_commands(config, prompt):

    python = sys.executable
    blender = shutil.which("blender") or "blender"

    engine = ROOT / "engine"

    episode = [
        "--episode",
        config.episode_id,
        "--language",
        config.language
    ]

    def python_command(script, extra=None):

        return [
            python,
            str(engine / script),
            *episode,
            *(extra or [])
        ]

    def blender_command(script, extra=None):

        return [
            blender,
            "-b",
            "--python-exit-code", "1",
            "--python",
            str(engine / script),
            "--",
            *episode,
            *(extra or [])
        ]

    return {

        "story": python_command(
            "production_story_engine.py",
            [
                "--model", config.model,
                "--prompt", prompt or ""
            ]
        ),

        "audio": python_command(
            "production_audio_engine.py",
            ["--voice-backend", config.voice_backend]
        ),

        "cast": python_command(
            "production_cast_engine.py",
            [
                "--prompt", prompt or "",
                "--voice-backend", config.voice_backend
            ]
        ),

        "animation": blender_command(
            "production_animation_runner.py",
            ["--threads", str(config.threads)]
        ),

        "camera": blender_command(
            "production_camera_engine.py"
        ),

        "environment": blender_command(
            "production_environment_runner.py"
        ),

        "render": blender_command(
            "production_render_engine.py",
            ["--threads", str(config.threads)]
        ),

        "subtitle": python_command(
            "production_subtitle_engine.py",
            ["--subtitle-style", config.subtitle_style]
        ),

        "quality": python_command(
            "production_quality_engine.py"
        )
    }


def stage_outputs(config, stage):

    outputs = {

        "story": [
            config.story
        ],

        "audio": [
            config.audio / "audio_manifest.json",
            config.audio / "conversation.wav",
            config.audio / "timeline.json",
            config.audio / "mouth_cues.json"
        ],

        "cast": [
            config.cast
        ],

        "animation": [
            config.animation / "conversation.blend",
            config.reports / "animation_report.json"
        ],

        "camera": [
            config.animation /
            "cinematic_conversation.blend",
            config.reports / "camera_report.json"
        ],

        "environment": [
            config.reports / "environment_report.json"
        ],

        "render": [
            config.renders / "raw_video.mp4",
            config.reports / "render_report.json"
        ],

        "subtitle": [
            config.subtitles / "conversation.srt",
            config.renders / "subtitled_video.mp4",
            config.reports / "subtitle_report.json"
        ],

        "quality": [
            config.reports / "quality_report.json"
        ]
    }

    paths = list(outputs[stage])

    if stage == "audio":

        manifest_path = config.audio / "audio_manifest.json"

        if manifest_path.is_file():

            manifest = json.loads(
                manifest_path.read_text(encoding="utf-8-sig")
            )

            if manifest.get("audio_mixing", False):

                paths.extend([
                    config.audio / "conversation_mixed.wav",
                    config.audio / "mix_report.json"
                ])

    if stage == "environment":

        story = json.loads(
            config.story.read_text(
                encoding="utf-8-sig"
            )
        )

        paths.append(
            config.scenes /
            f"{story['environment']}.blend"
        )

    return paths


def stage_fingerprints(config, stage):

    return {
        str(path.relative_to(config.root)):
        fingerprint(path)
        for path in stage_outputs(config, stage)
    }


def save_checkpoint(config, checkpoint):

    destination = (
        config.reports / "checkpoint.json"
    )

    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(checkpoint, indent=4),
        encoding="utf-8"
    )

    temporary.replace(destination)


def load_checkpoint(config):

    path = config.reports / "checkpoint.json"

    if path.is_file():

        checkpoint = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        if checkpoint["episode"] != config.episode_id:
            raise RuntimeError("Checkpoint episode mismatch")

        saved_style = checkpoint.get("subtitle_style", "viral")

        if saved_style != config.subtitle_style:
            raise RuntimeError(
                "Checkpoint subtitle style mismatch: "
                f"saved={saved_style}, "
                f"requested={config.subtitle_style}"
            )

        return checkpoint

    return {
        "episode": config.episode_id,
        "subtitle_style": config.subtitle_style,
        "status": "NEW",
        "current_stage": None,
        "prompt": None,
        "stages": {
            stage: {
                "status": "PENDING",
                "fingerprints": {}
            }
            for stage in STAGES
        }
    }


def resolve_prompt(config, checkpoint, prompt):

    if prompt:
        return prompt

    if checkpoint.get("prompt"):
        return checkpoint["prompt"]

    if config.cast.is_file():

        cast = json.loads(
            config.cast.read_text(
                encoding="utf-8-sig"
            )
        )

        return cast.get("prompt")

    return None


def find_recovery_stage(config, checkpoint):

    for stage in STAGES:

        record = checkpoint["stages"][stage]

        if record["status"] != "COMPLETED":
            return stage

        try:

            verify_stage(config, stage)

            actual = stage_fingerprints(
                config, stage
            )

            if actual != record["fingerprints"]:

                print(
                    "ARTIFACT CHANGE DETECTED:",
                    stage
                )

                return stage

        except Exception as error:

            print("INVALID STAGE:", stage)
            print("REASON:", error)

            return stage

    return None


def initialize_checkpoint(config, checkpoint):

    inspection = inspect_production(config)

    if inspection["status"] != "HEALTHY":

        raise RuntimeError(
            "Cannot adopt unhealthy production"
        )

    for stage in STAGES:

        verify_stage(config, stage)

        checkpoint["stages"][stage] = {
            "status": "COMPLETED",
            "fingerprints": stage_fingerprints(
                config, stage
            ),
            "adopted": True
        }

        print("CHECKPOINT ADOPTED:", stage)

    checkpoint["status"] = "COMPLETED"
    checkpoint["current_stage"] = None

    save_checkpoint(config, checkpoint)

    return checkpoint


def protect_advanced_voice_configuration(
    config,
    checkpoint,
    requested=None,
    existing=False
):

    from advanced_voice_config import AdvancedVoiceConfig

    if requested is not None:

        requested = AdvancedVoiceConfig.resolve(
            requested,
            config.language
        )

    saved = checkpoint.get("advanced_voice")

    if saved is not None:

        if checkpoint.get("advanced_voice_version") != AdvancedVoiceConfig.PROFILE_VERSION:
            raise RuntimeError(
                "Unsupported advanced voice checkpoint version"
            )

        if checkpoint.get("advanced_voice_language") != config.language:
            raise RuntimeError(
                "Advanced voice checkpoint language mismatch"
            )

        if checkpoint.get("advanced_voice_backend") != config.voice_backend:
            raise RuntimeError(
                "Advanced voice checkpoint backend mismatch"
            )

        saved = AdvancedVoiceConfig.validate(saved)

        if requested is not None and requested != saved:

            raise RuntimeError(
                "Advanced voice configuration mismatch. "
                "Resume using the original settings "
                "or create a new episode."
            )

        return saved

    if existing:

        if requested is not None:

            raise RuntimeError(
                "Legacy checkpoint has no verified advanced "
                "voice configuration. Create a new episode "
                "to use explicit advanced voice settings."
            )

        return None

    settings = AdvancedVoiceConfig.resolve(
        requested
        if requested is not None
        else AdvancedVoiceConfig.from_environment(),
        config.language
    )

    checkpoint["advanced_voice"] = settings

    checkpoint["advanced_voice_version"] = (
        AdvancedVoiceConfig.PROFILE_VERSION
    )

    checkpoint["advanced_voice_language"] = config.language
    checkpoint["advanced_voice_backend"] = config.voice_backend

    return settings


def run_pipeline(
    config,
    prompt=None,
    adopt_existing=False,
    from_stage=None,
    dry_run=False,
    story_file=None
):

    started = time.perf_counter()

    config.prepare()

    checkpoint = load_checkpoint(config)

    import os

    from advanced_voice_config import AdvancedVoiceConfig

    explicit = os.getenv(
        "TOONFORGE_ADVANCED_VOICE_EXPLICIT"
    ) == "1"

    requested = (
        AdvancedVoiceConfig.from_environment()
        if explicit
        else None
    )

    existing = (
        config.reports / "checkpoint.json"
    ).is_file()

    if adopt_existing and not existing:

        if explicit:
            raise RuntimeError(
                "Cannot verify advanced voice settings "
                "for adopted production artifacts"
            )

        settings = None

    else:

        settings = protect_advanced_voice_configuration(
            config,
            checkpoint,
            requested=requested,
            existing=existing
        )

    if settings is not None:

        environment = AdvancedVoiceConfig.production_environment(
            settings,
            config.language
        )

        for variable in AdvancedVoiceConfig.FEATURES.values():

            os.environ[variable] = environment[variable]

        print("ADVANCED VOICE CHECKPOINT: VERIFIED")

    else:

        print("ADVANCED VOICE CHECKPOINT: LEGACY")

    from environment_production_config import (
        EnvironmentProductionConfig
    )

    environment_explicit = (
        EnvironmentProductionConfig.explicitly_requested()
    )

    environment_requested = (
        EnvironmentProductionConfig.from_environment()
        if environment_explicit
        else None
    )

    if adopt_existing and not existing:

        if environment_explicit:

            raise RuntimeError(
                "Cannot verify environment settings "
                "for adopted production artifacts"
            )

        environment_settings = None

    else:

        environment_settings = (
            EnvironmentProductionConfig.protect(
                checkpoint,
                requested=environment_requested,
                existing=existing
            )
        )

    if environment_settings is not None:

        production_environment = (
            EnvironmentProductionConfig.production_environment(
                environment_settings
            )
        )

        for variable in (
            EnvironmentProductionConfig.FEATURES.values()
        ):

            os.environ[variable] = (
                production_environment[variable]
            )

        print("ENVIRONMENT CHECKPOINT: VERIFIED")

    else:

        print("ENVIRONMENT CHECKPOINT: LEGACY")

    from material_production_config import (
        MaterialProductionConfig
    )

    material_explicit = (
        MaterialProductionConfig.explicitly_requested()
    )

    material_requested = (
        MaterialProductionConfig.from_environment()
        if material_explicit
        else None
    )

    if adopt_existing and not existing:

        if material_explicit:

            raise RuntimeError(
                "Cannot verify material settings "
                "for adopted production artifacts"
            )

        material_settings = None

    else:

        material_settings = (
            MaterialProductionConfig.protect(
                checkpoint,
                requested=material_requested,
                existing=existing
            )
        )

    if material_settings is not None:

        material_environment = (
            MaterialProductionConfig.production_environment(
                material_settings
            )
        )

        for variable in MaterialProductionConfig.FEATURES.values():

            os.environ[variable] = (
                material_environment[variable]
            )

        print("MATERIAL CHECKPOINT: VERIFIED")

    else:

        print("MATERIAL CHECKPOINT: LEGACY")

    from lighting_production_config import (
        LightingProductionConfig
    )

    lighting_explicit = (
        LightingProductionConfig.explicitly_requested()
    )

    lighting_requested = (
        LightingProductionConfig.from_environment()
        if lighting_explicit
        else None
    )

    if adopt_existing and not existing:

        if lighting_explicit:

            raise RuntimeError(
                "Cannot verify lighting settings "
                "for adopted legacy episode"
            )

        lighting_settings = None

    else:

        lighting_settings = (
            LightingProductionConfig.protect(
                checkpoint,
                requested=lighting_requested,
                existing=existing
            )
        )

    if lighting_settings is not None:

        lighting_environment = (
            LightingProductionConfig.production_environment(
                lighting_settings
            )
        )

        for variable in LightingProductionConfig.FEATURES.values():

            os.environ[variable] = (
                lighting_environment[variable]
            )

        print("LIGHTING CHECKPOINT: VERIFIED")

    else:

        print("LIGHTING CHECKPOINT: LEGACY")

    repair_protected = validate_repair_guard(
        config,
        checkpoint,
        prompt=prompt,
        from_stage=from_stage,
        story_file=story_file,
        adopt_existing=adopt_existing
    )

    if repair_protected:
        print("REPAIR GUARD: ENABLED")

    resolved_prompt = resolve_prompt(
        config,
        checkpoint,
        prompt
    )

    if (
        prompt
        and checkpoint.get("prompt")
        and prompt != checkpoint["prompt"]
    ):

        from_stage = "story"

    checkpoint["prompt"] = resolved_prompt

    if story_file is not None:

        if adopt_existing:
            raise RuntimeError(
                "Cannot combine manual import with adoption"
            )

        if not resolved_prompt:
            raise RuntimeError(
                "Manual import requires a character prompt"
            )

        manual_story = load_manual_story(
            story_file,
            config.language
        )

        if (
            checkpoint.get("story_mode") != "MANUAL"
            or checkpoint.get("manual_story") != manual_story
        ):
            from_stage = "story"

        checkpoint["story_mode"] = "MANUAL"
        checkpoint["manual_story"] = manual_story

    story_mode = checkpoint.get(
        "story_mode", "AUTOMATIC"
    )

    if story_mode not in ("MANUAL", "AUTOMATIC"):
        raise RuntimeError("Invalid story mode")

    if (
        story_mode == "MANUAL"
        and not checkpoint.get("manual_story")
    ):
        raise RuntimeError(
            "Manual story missing from checkpoint"
        )

    print("STORY MODE:", story_mode)

    print("=" * 60)
    print("TOONFORGE CHECKPOINT EXECUTION ENGINE")
    print("=" * 60)

    print("EPISODE:", config.episode_id)

    if adopt_existing:

        if dry_run or from_stage:
            raise RuntimeError(
                "Adoption cannot be combined with "
                "dry-run or forced recovery"
            )

        initialize_checkpoint(
            config,
            checkpoint
        )

        print("TOONFORGE CHECKPOINT ADOPTION SUCCESS")

        return checkpoint

    recovery_stage = find_recovery_stage(
        config,
        checkpoint
    )

    if from_stage:

        if recovery_stage is None:

            recovery_stage = from_stage

        else:

            recovery_stage = STAGES[min(
                STAGES.index(recovery_stage),
                STAGES.index(from_stage)
            )]

    if recovery_stage is None:

        print("ALL STAGES ALREADY COMPLETED")
        print("NO REGENERATION REQUIRED")
        print("TOONFORGE CHECKPOINT RESUME SUCCESS")

        return checkpoint

    recovery_index = STAGES.index(recovery_stage)

    execution_plan = STAGES[recovery_index:]

    validate_repair_plan(
        repair_protected, execution_plan
    )

    print("RESUME FROM:", recovery_stage)

    print("EXECUTION PLAN:")

    for stage in execution_plan:
        print(" -", stage)

    if dry_run:

        print("DRY RUN: NO PRODUCTION FILES MODIFIED")

        return checkpoint

    if (
        ("story" in execution_plan
         or "cast" in execution_plan)
        and not resolved_prompt
    ):

        raise RuntimeError(
            "Original prompt required. "
            "Supply --prompt."
        )

    commands = stage_commands(
        config,
        resolved_prompt
    )

    # Invalidate downstream checkpoint records.

    for stage in execution_plan:

        checkpoint["stages"][stage] = {
            "status": "PENDING",
            "fingerprints": {}
        }

    checkpoint["status"] = "RUNNING"

    save_checkpoint(config, checkpoint)

    executed = []

    for stage in execution_plan:

        stage_started = time.perf_counter()

        checkpoint["current_stage"] = stage

        checkpoint["stages"][stage]["status"] = (
            "RUNNING"
        )

        save_checkpoint(config, checkpoint)

        print("\n" + "=" * 60)
        print("EXECUTING STAGE:", stage.upper())
        print("=" * 60)

        try:

            if repair_protected:

                validate_repair_guard(config, checkpoint)

                validate_repair_plan(
                    repair_protected, [stage]
                )

            if stage == "story" and story_mode == "MANUAL":

                import_manual_story(
                    config,
                    checkpoint["manual_story"]
                )

            else:

                subprocess.run(
                    commands[stage],
                    cwd=str(ROOT),
                    check=True
                )

            if repair_protected:
                validate_repair_guard(config, checkpoint)

            verify_stage(config, stage)

            hashes = stage_fingerprints(
                config,
                stage
            )

            checkpoint["stages"][stage] = {
                "status": "COMPLETED",
                "fingerprints": hashes,
                "execution_time": round(
                    time.perf_counter()
                    - stage_started,
                    3
                )
            }

            executed.append(stage)

            save_checkpoint(config, checkpoint)

            print("STAGE COMPLETED:", stage)

        except BaseException as error:

            checkpoint["status"] = "FAILED"

            checkpoint["stages"][stage] = {
                "status": "FAILED",
                "fingerprints": {},
                "error": str(error)
            }

            save_checkpoint(config, checkpoint)

            print("STAGE FAILED:", stage)
            print("ERROR:", error)
            print("RESUME AVAILABLE FROM:", stage)

            raise

    checkpoint["status"] = "COMPLETED"
    checkpoint["current_stage"] = None

    checkpoint["last_execution"] = {
        "executed_stages": executed,
        "skipped_stages": list(
            STAGES[:recovery_index]
        ),
        "execution_time": round(
            time.perf_counter() - started,
            3
        )
    }

    save_checkpoint(config, checkpoint)

    print("\n" + "=" * 60)
    print("CHECKPOINT EXECUTION SUMMARY")
    print("=" * 60)

    print("EXECUTED:", len(executed))
    print("SKIPPED:", recovery_index)
    print("FAILED:", 0)
    print("STATUS:", checkpoint["status"])

    print("TOONFORGE CHECKPOINT EXECUTION SUCCESS")

    return checkpoint


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument("--prompt")
    parser.add_argument("--story-file")

    parser.add_argument(
        "--threads",
        type=int,
        default=8
    )

    parser.add_argument(
        "--model",
        default="qwen2.5:7b"
    )

    parser.add_argument(
        "--adopt-existing",
        action="store_true"
    )

    parser.add_argument(
        "--from-stage",
        choices=STAGES
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--voice-backend",
        choices=["piper", "indic-parler", "kokoro"],
        default="piper"
    )

    parser.add_argument(
        "--subtitle-style",
        choices=("classic", "karaoke", "speaker", "viral", "cinematic"),
        default="viral"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        voice_backend=args.voice_backend,
        language=args.language,
        threads=args.threads,
        model=args.model,
        subtitle_style=args.subtitle_style
    )

    run_pipeline(
        config,
        prompt=args.prompt,
        adopt_existing=args.adopt_existing,
        from_stage=args.from_stage,
        dry_run=args.dry_run,
        story_file=args.story_file
    )


if __name__ == "__main__":
    main()
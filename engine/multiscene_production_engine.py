
import os
import json
import time
import shutil
import argparse
import subprocess

from pathlib import Path

from production_config import ProductionConfig, ROOT

from production_checkpoint_engine import stage_commands

from multiscene_casting_continuity import (
    prepare_multiscene_episodes
)

from multiscene_assembly_engine import (
    assemble_multiscene_video
)

from multiscene_story_structure import (
    validate_multiscene_story
)


PRODUCTION_STAGES = (
    "audio",
    "animation",
    "camera",
    "environment",
    "render"
)


def run_multiscene_production(
    story,
    casting,
    episode_prefix,
    output,
    threads=8,
    dry_run=False,
    assembly_only=False
):

    started = time.perf_counter()

    validate_multiscene_story(story)

    language = story["language"]
    backend = casting["voice_backend"]

    episodes = [
        f"{episode_prefix}_{index:03d}"
        for index in range(1, len(story["scenes"]) + 1)
    ]

    configs = [
        ProductionConfig(
            episode_id=episode,
            language=language,
            voice_backend=backend,
            threads=threads
        )
        for episode in episodes
    ]

    output = Path(output).resolve()

    env = os.environ.copy()

    defaults = {
        "TOONFORGE_PERSONALITY_VOICE": "1",
        "TOONFORGE_EMOTIONAL_VOICE": "1",
        "TOONFORGE_PERSPECTIVE_CAMERA": "1",
        "TOONFORGE_DETAILED_ENVIRONMENT": "1",
        "TOONFORGE_OUTLINE_MODE": "smooth",
        "TOONFORGE_NVENC": "1"
    }

    for key, value in defaults.items():
        env.setdefault(key, value)

    env["TOONFORGE_OUTLINE_MODE"] = "smooth"

    blender = shutil.which("blender")

    if not blender:

        candidate = Path(
            r"C:/Program Files/Blender Foundation/"
            r"Blender 4.5/blender.exe"
        )

        if candidate.is_file():
            blender = str(candidate)

    execution_plan = []

    for config in configs:

        commands = stage_commands(config, "")

        for stage in PRODUCTION_STAGES:

            command = list(commands[stage])

            if stage != "audio" and blender:
                command[0] = blender

            execution_plan.append({
                "episode": config.episode_id,
                "stage": stage,
                "command": command
            })

    if dry_run:

        for entry in execution_plan:

            print(
                entry["episode"],
                entry["stage"].upper()
            )

        return {
            "status": "DRY_RUN",
            "episodes": episodes,
            "planned_stages": len(execution_plan),
            "assembly_only": assembly_only,
            "failed": 0
        }

    completed = []

    if not assembly_only:

        if not blender:
            raise RuntimeError("Blender not found")

        prepare_multiscene_episodes(
            story,
            casting,
            episode_prefix
        )

        for entry in execution_plan:

            print("=" * 60, flush=True)

            print(
                "EPISODE:", entry["episode"],
                "STAGE:", entry["stage"].upper(),
                flush=True
            )

            stage_start = time.perf_counter()

            subprocess.run(
                entry["command"],
                cwd=str(ROOT),
                env=env,
                check=True
            )

            completed.append({
                "episode": entry["episode"],
                "stage": entry["stage"],
                "seconds": round(
                    time.perf_counter() - stage_start, 3
                )
            })

    assembly = assemble_multiscene_video(
        story,
        episodes,
        output
    )

    report = {
        "status": "COMPLETED",
        "title": story["title"],
        "episodes": episodes,
        "assembly_only": assembly_only,
        "executed_stages": len(completed),
        "stages": completed,
        "assembly": assembly,
        "execution_time": round(
            time.perf_counter() - started, 3
        ),
        "failed": 0
    }

    output.mkdir(parents=True, exist_ok=True)

    destination = output / "production_report.json"
    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(destination)

    print("UNIFIED MULTI-SCENE PRODUCTION SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--story-file", required=True)
    parser.add_argument("--casting-file", required=True)
    parser.add_argument("--episode-prefix", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--assembly-only", action="store_true")

    args = parser.parse_args()

    story = json.loads(
        Path(args.story_file).read_text(
            encoding="utf-8-sig"
        )
    )

    casting = json.loads(
        Path(args.casting_file).read_text(
            encoding="utf-8-sig"
        )
    )

    report = run_multiscene_production(
        story,
        casting,
        args.episode_prefix,
        args.output,
        threads=args.threads,
        dry_run=args.dry_run,
        assembly_only=args.assembly_only
    )

    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()

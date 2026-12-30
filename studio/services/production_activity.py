import psutil

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

PRODUCTION_NAMES = (
    "production_main.py",
    "multiscene_production_engine.py",
    "multiscene_assembly_engine.py",
    "production_animation_runner.py",
    "production_environment_runner.py",
    "production_audio_engine.py",
    "production_cast_engine.py",
    "production_animation_engine.py",
    "production_render_engine.py",
    "production_camera_engine.py",
    "production_environment_engine.py",
    "production_subtitle_engine.py",
    "production_quality_engine.py"
)


def scan_production_activity():

    active = []
    inaccessible = []

    for process in psutil.process_iter(
        ["pid", "name", "cmdline"]
    ):

        try:

            name = (
                process.info.get("name") or ""
            ).lower()

            if not any(
                token in name
                for token in (
                    "python",
                    "blender",
                    "ffmpeg",
                    "rhubarb"
                )
            ):

                continue

            arguments = process.info.get("cmdline")

            if not arguments:

                inaccessible.append(process.pid)

                continue

            command = " ".join(arguments).lower()

            production_script = any(
                script in command
                for script in PRODUCTION_NAMES
            )

            project_path = (
                str(ROOT).lower() in command
            )

            render_process = any(
                token in name
                for token in (
                    "blender",
                    "ffmpeg",
                    "rhubarb"
                )
            )

            if (
                production_script
                or project_path
                or render_process
            ):

                active.append({
                    "pid": process.pid,
                    "name": name,
                    "command": command
                })

        except psutil.NoSuchProcess:

            continue

        except (psutil.AccessDenied, OSError):

            inaccessible.append(process.pid)

    return {
        "active_processes": active,
        "inaccessible_processes": inaccessible,
        "active_count": len(active),
        "clear": (
            not active
            and not inaccessible
        )
    }

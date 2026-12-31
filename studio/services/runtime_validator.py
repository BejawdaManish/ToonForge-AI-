import sys
import shutil
import importlib.util

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def validate_runtime(request):

    checks = []

    def add(name, passed, detail=""):

        checks.append({
            "name": name,
            "passed": bool(passed),
            "detail": str(detail)
        })

    add(
        "Python",
        Path(sys.executable).is_file(),
        sys.executable
    )

    for tool in ("ffmpeg", "ffprobe", "blender"):

        location = shutil.which(tool)

        add(
            tool,
            location is not None,
            location or "Executable not found"
        )

    rhubarb = ROOT / "tools/rhubarb/rhubarb.exe"

    add(
        "Rhubarb Lip Sync",
        rhubarb.is_file(),
        rhubarb
    )

    add(
        "Production Engine",
        (ROOT / "production_main.py").is_file()
    )

    story = request["story"]

    for speaker, character in story["cast"].items():

        asset = (
            ROOT / "assets/characters/templates"
            / f"{character}.blend"
        )

        add(
            f"Character {speaker}: {character}",
            asset.is_file(),
            asset
        )

    backend = request["voice_backend"]

    if backend == "piper":

        add(
            "Piper TTS",
            importlib.util.find_spec("piper") is not None
        )

        for speaker, voice in story["voices"].items():

            model = ROOT / "assets/voices" / f"{voice}.onnx"

            config = model.with_suffix(".onnx.json")

            add(
                f"Voice {speaker}: {voice}",
                model.is_file() and config.is_file(),
                model
            )

    elif backend == "kokoro":

        engine = str(ROOT / "engine")

        if engine not in sys.path:
            sys.path.insert(0, engine)

        from production_config import ProductionConfig
        from manual_voice_engine import KOKORO_VOICES

        config = ProductionConfig(
            episode_id=request["episode"],
            language=request["language"],
            voice_backend=backend
        )

        add(
            "Kokoro Python",
            config.kokoro_python.is_file(),
            config.kokoro_python
        )

        for filename in (
            "kokoro-v1.0.onnx",
            "voices-v1.0.bin"
        ):
            model = config.kokoro_models / filename

            add(
                f"Kokoro model: {filename}",
                model.is_file(),
                model
            )

        worker = ROOT / "engine/kokoro_speech_worker.py"

        add(
            "Kokoro Speech Worker",
            worker.is_file(),
            worker
        )

        for speaker, voice in story["voices"].items():

            add(
                f"Voice {speaker}: {voice}",
                voice in KOKORO_VOICES,
                voice
            )

    elif backend == "indic-parler":

        engine = str(ROOT / "engine")

        if engine not in sys.path:
            sys.path.insert(0, engine)

        from production_config import ProductionConfig

        config = ProductionConfig(
            episode_id=request["episode"],
            language=request["language"],
            voice_backend=backend
        )

        add(
            "Indic Parler Python",
            config.parler_python.is_file(),
            config.parler_python
        )

    else:

        add("Voice Backend", False, backend)

    free_gb = shutil.disk_usage(ROOT).free / (1024 ** 3)

    add(
        "Available Storage",
        free_gb >= 5,
        f"{free_gb:.2f} GiB available"
    )

    failed = [
        check for check in checks
        if not check["passed"]
    ]

    return {
        "passed": not failed,
        "total_checks": len(checks),
        "passed_checks": len(checks) - len(failed),
        "failed_checks": len(failed),
        "checks": checks
    }

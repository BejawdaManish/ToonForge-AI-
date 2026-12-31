import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro


def generate_speech(request_path):

    request = json.loads(
        Path(request_path).read_text(encoding="utf-8-sig")
    )

    model_dir = Path(request["model_dir"])
    output = Path(request["output_dir"])
    dialogue = request["dialogue"]

    output.mkdir(parents=True, exist_ok=True)

    start = time.perf_counter()

    kokoro = Kokoro(
        str(model_dir / "kokoro-v1.0.onnx"),
        str(model_dir / "voices-v1.0.bin")
    )

    available = set(kokoro.get_voices())

    print("KOKORO MODEL LOADED", flush=True)

    results = []

    for index, line in enumerate(dialogue):

        voice = line["voice_model"]
        text = line["text"].strip()

        if voice not in available:
            raise ValueError(f"Unknown Kokoro voice: {voice}")

        if not text:
            raise ValueError(f"Empty dialogue: {index}")

        line_start = time.perf_counter()

        audio, rate = kokoro.create(
            text,
            voice=voice,
            speed=float(line.get("speed", 1.0)),
            lang="en-us"
        )

        if (
            len(audio) == 0
            or not np.isfinite(audio).all()
            or np.max(np.abs(audio)) == 0
        ):
            raise RuntimeError(f"Invalid audio: {index}")

        path = output / f"line_{index}_raw.wav"

        sf.write(str(path), audio, rate)

        result = {
            "index": index,
            "speaker": line["speaker"],
            "voice_model": voice,
            "sample_rate": rate,
            "duration": round(len(audio) / rate, 4),
            "generation_seconds": round(
                time.perf_counter() - line_start, 3
            ),
            "file": path.name
        }

        results.append(result)

        print(
            "GENERATED:",
            index,
            voice,
            result["duration"],
            flush=True
        )

    manifest = {
        "voice_backend": "kokoro",
        "total_lines": len(results),
        "generation_seconds": round(
            time.perf_counter() - start, 3
        ),
        "lines": results
    }

    (output / "kokoro_manifest.json").write_text(
        json.dumps(manifest, indent=4),
        encoding="utf-8"
    )

    print("KOKORO SPEECH GENERATION SUCCESS", flush=True)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True)

    args = parser.parse_args()

    generate_speech(args.request)

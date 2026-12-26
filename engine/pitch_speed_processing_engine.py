import math
import wave
import subprocess
import tempfile

from pathlib import Path


class PitchSpeedProcessingEngine:

    @staticmethod
    def inspect_audio(path):

        with wave.open(str(path), "rb") as wav:

            return {
                "channels": wav.getnchannels(),
                "sample_rate": wav.getframerate(),
                "sample_width": wav.getsampwidth(),
                "samples": wav.getnframes(),
                "duration": (
                    wav.getnframes()
                    / wav.getframerate()
                )
            }

    @classmethod
    def process(
        cls,
        path,
        profile,
        ffmpeg="ffmpeg"
    ):

        path = Path(path)

        if not path.is_file():
            raise FileNotFoundError(path)

        before = cls.inspect_audio(path)

        if (
            before["channels"] != 1
            or before["sample_width"] != 2
            or before["samples"] <= 0
        ):
            raise ValueError("Invalid speech audio format")

        pitch = float(profile["pitch_ratio"])
        tempo = float(profile["tempo_ratio"])

        if not math.isfinite(pitch) or not math.isfinite(tempo):
            raise ValueError("Invalid pitch or tempo")

        if not 2 ** (-2 / 12) <= pitch <= 2 ** (2 / 12):
            raise ValueError("Pitch outside supported limits")

        if not 0.94 <= tempo <= 1.04:
            raise ValueError("Tempo outside supported limits")

        if (
            not profile.get("active", False)
            or (pitch == 1.0 and tempo == 1.0)
        ):

            return {
                "processed": False,
                "before": before,
                "after": before,
                "pitch_ratio": 1.0,
                "tempo_ratio": 1.0
            }

        audio_filter = (
            f"rubberband=tempo={tempo:.9f}"
            f":pitch={pitch:.9f}"
            ":formant=preserved"
            ":pitchq=quality"
        )

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            prefix="pitch_speed_",
            dir=path.parent,
            delete=False
        ) as handle:

            temporary = Path(handle.name)

        try:

            subprocess.run(
                [
                    str(ffmpeg),
                    "-y",
                    "-hide_banner",
                    "-loglevel", "error",
                    "-i", str(path),
                    "-af", audio_filter,
                    "-ac", "1",
                    "-ar", str(before["sample_rate"]),
                    "-c:a", "pcm_s16le",
                    str(temporary)
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=120
            )

            after = cls.inspect_audio(temporary)

            for key in (
                "channels",
                "sample_rate",
                "sample_width"
            ):

                if after[key] != before[key]:
                    raise RuntimeError(
                        f"Audio format changed: {key}"
                    )

            if after["samples"] <= 0:
                raise RuntimeError("Empty processed speech")

            expected = before["duration"] / tempo

            tolerance = max(
                0.08,
                expected * 0.05
            )

            if abs(after["duration"] - expected) > tolerance:
                raise RuntimeError(
                    "Processed duration outside tolerance"
                )

            temporary.replace(path)

            return {
                "processed": True,
                "before": before,
                "after": after,
                "pitch_ratio": pitch,
                "tempo_ratio": tempo,
                "expected_duration": expected
            }

        finally:

            if temporary.exists():
                temporary.unlink()

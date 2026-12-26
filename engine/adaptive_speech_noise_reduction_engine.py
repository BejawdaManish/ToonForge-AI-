import math
import wave
import tempfile
import subprocess

from pathlib import Path


class AdaptiveSpeechNoiseReductionEngine:

    MIN_REDUCTION = 3.0
    MAX_REDUCTION = 9.0

    @classmethod
    def evaluate(
        cls,
        noise_floor_dbfs=None,
        strength=1.0,
        enabled=True
    ):

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid noise reduction strength")

        strength = max(0.0, min(1.0, strength))

        if noise_floor_dbfs is not None:

            noise_floor_dbfs = float(noise_floor_dbfs)

            if (
                not math.isfinite(noise_floor_dbfs)
                or not -120.0 <= noise_floor_dbfs <= 0.0
            ):
                raise ValueError("Invalid noise floor")

        reduction = 0.0
        reason = "noise_floor_unavailable"

        if not enabled or strength == 0.0:

            reason = "disabled"

        elif noise_floor_dbfs is not None:

            if noise_floor_dbfs <= -50.0:

                reason = "clean_audio"

            elif noise_floor_dbfs > -25.0:

                reason = "manual_review_required"

            else:

                reduction = min(
                    cls.MAX_REDUCTION,
                    max(
                        cls.MIN_REDUCTION,
                        (noise_floor_dbfs + 50.0) * 0.4
                    )
                ) * strength

                reason = "noise_reduction_required"

        return {
            "enabled": bool(enabled),
            "active": reduction > 0.0,
            "noise_floor_dbfs": noise_floor_dbfs,
            "reduction_db": round(reduction, 6),
            "strength": strength,
            "reason": reason
        }

    @staticmethod
    def inspect_audio(path):

        with wave.open(str(path), "rb") as wav:

            return {
                "channels": wav.getnchannels(),
                "sample_rate": wav.getframerate(),
                "sample_width": wav.getsampwidth(),
                "samples": wav.getnframes()
            }

    @classmethod
    def process(cls, path, profile, ffmpeg="ffmpeg"):

        path = Path(path)

        before = cls.inspect_audio(path)

        if (
            before["channels"] != 1
            or before["sample_width"] != 2
            or before["samples"] <= 0
        ):
            raise ValueError("Invalid speech audio")

        if not profile["active"]:

            return {
                "processed": False,
                "before": before,
                "after": before,
                "reason": profile["reason"]
            }

        reduction = float(profile["reduction_db"])
        noise_floor = float(profile["noise_floor_dbfs"])

        if (
            not math.isfinite(reduction)
            or not 0.0 < reduction <= cls.MAX_REDUCTION
            or not math.isfinite(noise_floor)
            or not -50.0 < noise_floor <= -25.0
        ):
            raise ValueError("Invalid noise reduction profile")

        audio_filter = (
            f"afftdn=nr={max(0.01, reduction):.6f}"
            f":nf={noise_floor:.6f}"
            ":tn=0"
        )

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            prefix="noise_reduction_",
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

            if after != before:
                raise RuntimeError(
                    "Audio format or sample count changed"
                )

            temporary.replace(path)

            return {
                "processed": True,
                "before": before,
                "after": after,
                "reduction_db": reduction,
                "reason": profile["reason"]
            }

        finally:

            temporary.unlink(missing_ok=True)

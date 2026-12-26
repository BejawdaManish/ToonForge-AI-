import math
import tempfile
import subprocess

from pathlib import Path

from adaptive_speech_noise_reduction_engine import (
    AdaptiveSpeechNoiseReductionEngine
)


class DynamicRangeCompressionEngine:

    @classmethod
    def evaluate(
        cls,
        crest_factor_db,
        peak_dbfs,
        strength=1.0,
        enabled=True
    ):

        crest = float(crest_factor_db)
        peak = float(peak_dbfs)
        strength = float(strength)

        if not all(
            math.isfinite(value)
            for value in (crest, peak, strength)
        ):
            raise ValueError("Invalid compression parameters")

        if crest < 0 or peak > 0:
            raise ValueError("Invalid audio measurements")

        strength = max(0.0, min(1.0, strength))

        ratio = 1.0
        threshold = -12.0
        reason = "compression_not_required"

        if not enabled or strength == 0:

            reason = "disabled"

        elif crest >= 12.0 and peak > -12.0:

            target_ratio = min(
                2.5,
                1.5 + (crest - 12.0) * 0.10
            )

            ratio = (
                1.0
                + (target_ratio - 1.0) * strength
            )

            reason = "adaptive_peak_control"

        return {
            "enabled": bool(enabled),
            "active": ratio > 1.0,
            "crest_factor_db": crest,
            "peak_dbfs": peak,
            "threshold_db": threshold,
            "ratio": round(ratio, 6),
            "attack_ms": 10.0,
            "release_ms": 120.0,
            "makeup_gain": 1.0,
            "strength": strength,
            "reason": reason
        }

    @classmethod
    def process(cls, path, profile, ffmpeg="ffmpeg"):

        path = Path(path)

        inspect = (
            AdaptiveSpeechNoiseReductionEngine.inspect_audio
        )

        before = inspect(path)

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

        ratio = float(profile["ratio"])
        threshold_db = float(profile["threshold_db"])
        attack = float(profile["attack_ms"])
        release = float(profile["release_ms"])

        if not all(
            math.isfinite(value)
            for value in (
                ratio, threshold_db, attack, release
            )
        ):
            raise ValueError("Invalid compression profile")

        if not (
            1.0 < ratio <= 2.5
            and -24.0 <= threshold_db <= -6.0
            and 5.0 <= attack <= 30.0
            and 50.0 <= release <= 300.0
        ):
            raise ValueError("Compression outside limits")

        threshold = 10 ** (threshold_db / 20.0)

        audio_filter = (
            f"acompressor=threshold={threshold:.9f}"
            f":ratio={ratio:.6f}"
            f":attack={attack:.3f}"
            f":release={release:.3f}"
            ":makeup=1"
            ":knee=2.828"
            ":detection=rms"
        )

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            prefix="compression_",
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

            after = inspect(temporary)

            if after != before:
                raise RuntimeError(
                    "Audio format or sample count changed"
                )

            temporary.replace(path)

            return {
                "processed": True,
                "before": before,
                "after": after,
                "ratio": ratio,
                "threshold_db": threshold_db,
                "reason": profile["reason"]
            }

        finally:

            temporary.unlink(missing_ok=True)

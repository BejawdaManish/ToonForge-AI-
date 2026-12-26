import math
import tempfile
import subprocess

from pathlib import Path

from audio_quality_analysis_engine import (
    AudioQualityAnalysisEngine
)


class PerceivedLoudnessNormalizationEngine:

    TARGET_LUFS = -16.0
    TRUE_PEAK_LIMIT = -1.5
    MAX_GAIN_DB = 8.0
    MIN_GAIN_DB = -12.0
    TOLERANCE = 0.2

    @classmethod
    def evaluate(
        cls,
        integrated_lufs,
        true_peak_dbtp,
        target_lufs=-16.0,
        strength=1.0,
        enabled=True
    ):

        loudness = float(integrated_lufs)
        peak = float(true_peak_dbtp)
        target = float(target_lufs)
        strength = float(strength)

        if not all(
            math.isfinite(value)
            for value in (
                loudness, peak, target, strength
            )
        ):
            raise ValueError("Invalid loudness parameters")

        if not -24.0 <= target <= -14.0:
            raise ValueError("Unsupported loudness target")

        strength = max(0.0, min(1.0, strength))

        requested_gain = (target - loudness) * strength

        gain = 0.0
        reason = "normalization_not_required"

        if not enabled or strength == 0.0:

            reason = "disabled"

        elif loudness <= -65.0:

            reason = "silent_or_low_energy_audio"

        else:

            gain = max(
                cls.MIN_GAIN_DB,
                min(cls.MAX_GAIN_DB, requested_gain)
            )

            # Reserve additional true-peak headroom.
            peak_safe_gain = (
                cls.TRUE_PEAK_LIMIT - 0.1 - peak
            )

            gain = min(gain, peak_safe_gain)

            if abs(gain) < cls.TOLERANCE and (
                peak <= cls.TRUE_PEAK_LIMIT
            ):

                gain = 0.0

            elif gain < requested_gain - cls.TOLERANCE:

                reason = "peak_or_gain_limited"

            else:

                reason = "loudness_normalization"

        return {
            "enabled": bool(enabled),
            "active": gain != 0.0,
            "integrated_lufs": loudness,
            "true_peak_dbtp": peak,
            "target_lufs": target,
            "requested_gain_db": round(requested_gain, 6),
            "gain_db": round(gain, 6),
            "predicted_lufs": round(loudness + gain, 6),
            "predicted_peak_dbtp": round(peak + gain, 6),
            "strength": strength,
            "reason": reason
        }

    @classmethod
    def process(cls, path, profile, ffmpeg="ffmpeg"):

        path = Path(path)

        before = AudioQualityAnalysisEngine.analyze(path)

        if not profile["active"]:

            return {
                "processed": False,
                "before": before,
                "after": before,
                "reason": profile["reason"]
            }

        gain = float(profile["gain_db"])

        if (
            not math.isfinite(gain)
            or not -24.0 <= gain <= cls.MAX_GAIN_DB
        ):
            raise ValueError("Invalid normalization gain")

        if before["silent"]:
            raise ValueError("Cannot normalize silent audio")

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            prefix="loudness_",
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
                    "-af", f"volume={gain:.6f}dB",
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

            after = AudioQualityAnalysisEngine.analyze(
                temporary
            )

            for key in (
                "sample_rate",
                "channels",
                "sample_width",
                "samples"
            ):

                if before[key] != after[key]:

                    raise RuntimeError(
                        f"Audio format changed: {key}"
                    )

            if after["clipped_samples"] != 0:
                raise RuntimeError("Clipping detected")

            if after["true_peak_dbtp"] > cls.TRUE_PEAK_LIMIT:
                raise RuntimeError("True peak limit exceeded")

            if after["silent"]:
                raise RuntimeError("Processed audio is silent")

            expected_lufs = before["integrated_lufs"] + gain

            if abs(
                after["integrated_lufs"] - expected_lufs
            ) > 0.5:

                raise RuntimeError(
                    "Unexpected loudness adjustment"
                )

            temporary.replace(path)

            return {
                "processed": True,
                "before": before,
                "after": after,
                "gain_db": gain,
                "target_lufs": profile["target_lufs"],
                "reason": profile["reason"]
            }

        finally:

            temporary.unlink(missing_ok=True)

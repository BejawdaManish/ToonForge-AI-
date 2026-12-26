import math
import tempfile
import subprocess

from pathlib import Path

from audio_quality_analysis_engine import (
    AudioQualityAnalysisEngine as Analyzer
)


class SpeechClarityPeakProtectionEngine:

    TRUE_PEAK_LIMIT = -1.5
    SAFETY_MARGIN = 0.15

    @classmethod
    def evaluate(
        cls,
        clarity_strength=0.5,
        enabled=True
    ):

        strength = float(clarity_strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid clarity strength")

        strength = max(0.0, min(1.0, strength))

        if not enabled:
            strength = 0.0

        return {
            "enabled": bool(enabled),
            "clarity_strength": strength,
            "highpass_hz": 65.0,
            "presence_hz": 2500.0,
            "presence_gain_db": round(
                1.5 * strength, 6
            ),
            "presence_width": 1.0,
            "true_peak_limit": cls.TRUE_PEAK_LIMIT
        }

    @staticmethod
    def apply_filter(
        source,
        destination,
        audio_filter,
        sample_rate,
        ffmpeg
    ):

        subprocess.run(
            [
                str(ffmpeg),
                "-y",
                "-hide_banner",
                "-loglevel", "error",
                "-i", str(source),
                "-af", audio_filter,
                "-ac", "1",
                "-ar", str(sample_rate),
                "-c:a", "pcm_s16le",
                str(destination)
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120
        )

    @classmethod
    def process(cls, path, profile, ffmpeg="ffmpeg"):

        path = Path(path)

        before = Analyzer.analyze(
            path,
            ffmpeg=ffmpeg
        )

        if not profile["enabled"] or before["silent"]:

            return {
                "processed": False,
                "before": before,
                "after": before,
                "peak_correction_db": 0.0
            }

        strength = float(
            profile["clarity_strength"]
        )

        gain = float(
            profile["presence_gain_db"]
        )

        if not (
            math.isfinite(strength)
            and math.isfinite(gain)
            and 0 <= strength <= 1
            and 0 <= gain <= 1.5
        ):
            raise ValueError("Invalid clarity profile")

        peak = before["true_peak_dbtp"]

        if strength == 0 and (
            peak is None
            or peak <= cls.TRUE_PEAK_LIMIT
        ):

            return {
                "processed": False,
                "before": before,
                "after": before,
                "peak_correction_db": 0.0
            }

        with tempfile.TemporaryDirectory(
            prefix="clarity_",
            dir=path.parent
        ) as directory:

            folder = Path(directory)

            intermediate = folder / "clarity.wav"
            final = folder / "protected.wav"

            filters = []

            if strength > 0:

                filters.extend([
                    "highpass=f=65:p=2",
                    (
                        "equalizer=f=2500:"
                        "t=q:w=1:"
                        f"g={gain:.6f}"
                    )
                ])

            if not filters:
                filters.append("anull")

            # Initial headroom prevents EQ-induced clipping.
            filters.insert(0, "volume=-2dB")

            cls.apply_filter(
                path,
                intermediate,
                ",".join(filters),
                before["sample_rate"],
                ffmpeg
            )

            measured = Analyzer.analyze(
                intermediate,
                ffmpeg=ffmpeg
            )

            if measured["true_peak_dbtp"] is None:
                raise RuntimeError(
                    "True peak measurement unavailable"
                )

            correction = min(
                2.0,
                cls.TRUE_PEAK_LIMIT
                - cls.SAFETY_MARGIN
                - measured["true_peak_dbtp"]
            )

            cls.apply_filter(
                intermediate,
                final,
                f"volume={correction:.6f}dB",
                before["sample_rate"],
                ffmpeg
            )

            after = Analyzer.analyze(
                final,
                ffmpeg=ffmpeg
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

            final.replace(path)

            return {
                "processed": True,
                "before": before,
                "after": after,
                "clarity_strength": strength,
                "presence_gain_db": gain,
                "peak_correction_db": round(
                    correction - 2.0, 6
                )
            }

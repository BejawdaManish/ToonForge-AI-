import math
import shutil
import tempfile

from pathlib import Path

from audio_quality_analysis_engine import (
    AudioQualityAnalysisEngine as Analyzer
)

from adaptive_speech_noise_reduction_engine import (
    AdaptiveSpeechNoiseReductionEngine as NoiseReduction
)

from dynamic_range_compression_engine import (
    DynamicRangeCompressionEngine as Compression
)

from perceived_loudness_normalization_engine import (
    PerceivedLoudnessNormalizationEngine as Loudness
)

from speech_clarity_peak_protection_engine import (
    SpeechClarityPeakProtectionEngine as Clarity
)


class UnifiedAudioMasteringEngine:

    @classmethod
    def process(
        cls,
        path,
        enabled=True,
        strength=1.0,
        target_lufs=-16.0,
        noise_floor_dbfs=None,
        clarity_enabled=True,
        compression_enabled=True,
        normalization_enabled=True,
        ffmpeg="ffmpeg"
    ):

        path = Path(path)

        strength = float(strength)
        target_lufs = float(target_lufs)

        if not math.isfinite(strength):
            raise ValueError("Invalid mastering strength")

        if not (
            math.isfinite(target_lufs)
            and -24 <= target_lufs <= -14
        ):
            raise ValueError("Invalid loudness target")

        strength = max(0.0, min(1.0, strength))

        before = Analyzer.analyze(
            path,
            ffmpeg=ffmpeg
        )

        stages = {}

        if (
            not enabled
            or strength == 0
            or before["silent"]
            or before["integrated_lufs"] is None
        ):

            return {
                "processed": False,
                "before": before,
                "after": before,
                "stages": stages,
                "strength": strength,
                "target_lufs": target_lufs,
                "reason": "mastering_bypassed"
            }

        with tempfile.TemporaryDirectory(
            prefix="mastering_",
            dir=path.parent
        ) as directory:

            working = Path(directory) / "working.wav"

            shutil.copy2(path, working)

            # Stage 1: Conservative noise reduction.

            noise_profile = NoiseReduction.evaluate(
                noise_floor_dbfs,
                strength=strength
            )

            stages["noise_reduction"] = (
                NoiseReduction.process(
                    working,
                    noise_profile,
                    ffmpeg=ffmpeg
                )
            )

            # Stage 2: Gentle speech clarity.

            clarity_profile = Clarity.evaluate(
                clarity_strength=0.5 * strength,
                enabled=clarity_enabled
            )

            stages["clarity"] = Clarity.process(
                working,
                clarity_profile,
                ffmpeg=ffmpeg
            )

            # Stage 3: Adaptive compression.

            current = Analyzer.analyze(
                working,
                ffmpeg=ffmpeg
            )

            compression_profile = Compression.evaluate(
                current["crest_factor_db"],
                current["sample_peak_dbfs"],
                strength=strength,
                enabled=compression_enabled
            )

            stages["compression"] = Compression.process(
                working,
                compression_profile,
                ffmpeg=ffmpeg
            )

            # Stage 4: Perceived loudness normalization.

            current = Analyzer.analyze(
                working,
                ffmpeg=ffmpeg
            )

            loudness_profile = Loudness.evaluate(
                current["integrated_lufs"],
                current["true_peak_dbtp"],
                target_lufs=target_lufs,
                strength=strength,
                enabled=normalization_enabled
            )

            stages["normalization"] = Loudness.process(
                working,
                loudness_profile,
                ffmpeg=ffmpeg
            )

            # Stage 5: Final peak protection.

            stages["peak_protection"] = Clarity.process(
                working,
                Clarity.evaluate(0.0),
                ffmpeg=ffmpeg
            )

            after = Analyzer.analyze(
                working,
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

            if after["silent"]:
                raise RuntimeError("Mastered audio is silent")

            if after["clipped_samples"] != 0:
                raise RuntimeError("Mastered audio is clipped")

            if (
                after["true_peak_dbtp"] is None
                or after["true_peak_dbtp"] > -1.5
            ):
                raise RuntimeError("True peak limit exceeded")

            processed = any(
                stage["processed"]
                for stage in stages.values()
            )

            if processed:

                working.replace(path)

            after["file"] = str(path)

            return {
                "processed": processed,
                "before": before,
                "after": after,
                "stages": stages,
                "strength": strength,
                "target_lufs": target_lufs,
                "loudness_change": round(
                    after["integrated_lufs"]
                    - before["integrated_lufs"],
                    4
                ),
                "target_reached": (
                    abs(
                        after["integrated_lufs"]
                        - target_lufs
                    ) <= 0.5
                ),
                "reason": "mastering_completed"
            }

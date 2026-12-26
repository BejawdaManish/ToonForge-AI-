import json
import math
import re
import wave
import subprocess

from pathlib import Path

import numpy as np


class AudioQualityAnalysisEngine:

    TARGET_LUFS = -16.0
    TARGET_TRUE_PEAK = -1.5

    @staticmethod
    def db(value):

        return 20.0 * math.log10(
            max(float(value), 1e-12)
        )

    @classmethod
    def analyze(cls, path, ffmpeg="ffmpeg"):

        path = Path(path)

        if not path.is_file():
            raise FileNotFoundError(path)

        with wave.open(str(path), "rb") as wav:

            channels = wav.getnchannels()
            sample_rate = wav.getframerate()
            sample_width = wav.getsampwidth()
            frames = wav.getnframes()

            if channels != 1 or sample_width != 2:
                raise ValueError("Expected mono PCM16 audio")

            if frames <= 0:
                raise ValueError("Empty audio")

            pcm = wav.readframes(frames)

        raw = np.frombuffer(
            pcm,
            dtype="<i2"
        )

        samples = raw.astype(np.float64) / 32768.0

        peak = float(np.max(np.abs(samples)))

        rms = float(
            np.sqrt(np.mean(samples ** 2))
        )

        dc_offset = float(np.mean(samples))

        clipping = int(
            np.count_nonzero(
                (raw == 32767) | (raw == -32768)
            )
        )

        rms_db = cls.db(rms)
        peak_db = cls.db(peak)

        window_size = max(
            1,
            round(sample_rate * 0.020)
        )

        window_levels = []

        for start in range(
            0, len(samples), window_size
        ):

            window = samples[
                start:start + window_size
            ]

            window_rms = float(
                np.sqrt(np.mean(window ** 2))
            )

            window_levels.append(
                cls.db(window_rms)
            )

        low_energy_percent = (
            100.0
            * sum(
                level < -50.0
                for level in window_levels
            )
            / len(window_levels)
        )

        result = subprocess.run(
            [
                str(ffmpeg),
                "-hide_banner",
                "-nostats",
                "-i", str(path),
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json",
                "-f", "null", "-"
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=120
        )

        matches = re.findall(
            r"\{[^{}]*\}",
            result.stderr
        )

        measurement = None

        for block in reversed(matches):

            data = json.loads(block)

            if "input_i" in data:

                measurement = data
                break

        if measurement is None:
            raise RuntimeError(
                "Loudness measurement unavailable"
            )

        def finite_metric(key):

            value = float(measurement[key])

            return value if math.isfinite(value) else None

        loudness = finite_metric("input_i")
        true_peak = finite_metric("input_tp")
        loudness_range = finite_metric("input_lra")

        silent = peak == 0.0

        return {
            "file": str(path),
            "sample_rate": sample_rate,
            "channels": channels,
            "sample_width": sample_width,
            "samples": frames,
            "duration": frames / sample_rate,
            "rms_dbfs": round(rms_db, 4),
            "sample_peak_dbfs": round(peak_db, 4),
            "true_peak_dbtp": true_peak,
            "integrated_lufs": loudness,
            "loudness_range_lu": loudness_range,
            "crest_factor_db": (
                round(peak_db - rms_db, 4)
                if not silent else None
            ),
            "dc_offset": round(dc_offset, 8),
            "clipped_samples": clipping,
            "low_energy_percent": round(
                low_energy_percent, 4
            ),
            "silent": silent,
            "loudness_adjustment_db": (
                round(cls.TARGET_LUFS - loudness, 4)
                if loudness is not None else None
            ),
            "peak_protection_required": (
                true_peak is not None
                and true_peak > cls.TARGET_TRUE_PEAK
            )
        }

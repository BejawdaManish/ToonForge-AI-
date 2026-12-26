import math
import wave
from array import array


class AudioSpeechIntensityEngine:

    PROFILE_VERSION = 1

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    @classmethod
    def analyze(cls, path, fps=30):

        if not isinstance(fps, int) or fps <= 0:
            raise ValueError("Invalid frame rate")

        with wave.open(str(path), "rb") as wav:

            if (
                wav.getnchannels() != 1
                or wav.getsampwidth() != 2
            ):
                raise ValueError("Expected mono PCM16 audio")

            sample_rate = wav.getframerate()

            samples = array(
                "h",
                wav.readframes(wav.getnframes())
            )

        if not samples:
            raise ValueError("Empty speech audio")

        total_frames = math.ceil(
            len(samples) * fps / sample_rate
        )

        energies = []

        for index in range(total_frames):

            start = index * sample_rate // fps

            end = min(
                len(samples),
                (index + 1) * sample_rate // fps
            )

            chunk = samples[start:end]

            rms = math.sqrt(
                sum((v / 32768.0) ** 2 for v in chunk)
                / max(1, len(chunk))
            )

            energies.append(rms)

        peak = max(energies)

        if peak <= 0.001:

            intensity = [0.0] * total_frames

        else:

            intensity = []

            for index, energy in enumerate(energies):

                if energy <= 0.001:

                    intensity.append(0.0)

                    continue

                neighbors = energies[
                    max(0, index - 1):
                    min(total_frames, index + 2)
                ]

                smoothed = (
                    0.6 * energy
                    + 0.4 * sum(neighbors) / len(neighbors)
                )

                intensity.append(
                    min(1.0, smoothed / peak)
                )

        return {
            "profile_version": cls.PROFILE_VERSION,
            "sample_rate": sample_rate,
            "samples": len(samples),
            "fps": fps,
            "total_frames": total_frames,
            "duration": len(samples) / sample_rate,
            "peak_rms": peak,
            "intensity": intensity
        }

    @classmethod
    def sample(cls, profile, time):

        if not math.isfinite(time):
            raise ValueError("Invalid speech time")

        if time < 0 or time >= profile["duration"]:
            return 0.0

        values = profile["intensity"]

        position = time * profile["fps"]

        index = min(
            len(values) - 1,
            int(position)
        )

        following = min(
            len(values) - 1,
            index + 1
        )

        weight = position - index

        return (
            values[index] * (1.0 - weight)
            + values[following] * weight
        )

    @classmethod
    def evaluate(
        cls,
        pose,
        intensity,
        strength=1.0,
        speaking=True,
        enabled=True
    ):

        width, opening = pose

        if not all(
            math.isfinite(v)
            for v in (width, opening, intensity, strength)
        ):
            raise ValueError("Invalid intensity input")

        if width <= 0 or opening <= 0:
            raise ValueError("Invalid mouth dimensions")

        strength = max(0.0, min(1.0, strength))

        intensity = max(0.0, min(1.0, intensity))

        if (
            not enabled
            or not speaking
            or strength == 0.0
            or opening <= 0.10
        ):
            return tuple(pose)

        articulation = cls.smoothstep(
            (opening - 0.10) / 0.35
        )

        rounded_protection = cls.smoothstep(
            (width - 0.40) / 0.40
        )

        gain = strength * articulation

        variation = (intensity - 0.5) * 2.0

        result_width = width * (
            1.0
            + 0.035 * variation
            * gain * rounded_protection
        )

        result_opening = opening * (
            1.0 + 0.10 * variation * gain
        )

        return (
            max(
                min(0.40, width),
                min(max(1.20, width), result_width)
            ),
            max(
                min(0.045, opening),
                min(max(1.65, opening), result_opening)
            )
        )

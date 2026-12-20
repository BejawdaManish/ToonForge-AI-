import math
import wave

from array import array
from pathlib import Path


TARGET_RMS = -20.0
PEAK_LIMIT = -3.0

EMOTION_PAUSES = {
    "neutral": 0.30,
    "happy": 0.20,
    "angry": 0.15,
    "confused": 0.55,
    "surprised": 0.45,
    "sad": 0.60
}


def dialogue_pause(line, index, total):

    if index == total - 1:
        return 0.60

    if index == total - 2:
        return 0.75

    return EMOTION_PAUSES.get(
        line.get("emotion", "neutral"),
        0.30
    )


def balance_audio(path):

    path = Path(path)

    with wave.open(str(path), "rb") as wav:

        params = wav.getparams()

        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2

        samples = array(
            "h",
            wav.readframes(wav.getnframes())
        )

    if not samples:
        raise RuntimeError("Empty speech audio")

    rms = math.sqrt(
        sum(float(x) ** 2 for x in samples)
        / len(samples)
    )

    peak = max(abs(x) for x in samples)

    if rms <= 0 or peak <= 0:
        raise RuntimeError("Silent speech audio")

    target = 32767 * 10 ** (TARGET_RMS / 20)

    ceiling = 32767 * 10 ** (PEAK_LIMIT / 20)

    gain = min(
        target / rms,
        ceiling / peak
    )

    fade = min(
        round(params.framerate * 0.005),
        len(samples) // 2
    )

    processed = array("h")

    for index, sample in enumerate(samples):

        envelope = 1.0

        if fade:

            if index < fade:
                envelope = index / fade

            elif index >= len(samples) - fade:
                envelope = (
                    len(samples) - 1 - index
                ) / fade

        value = round(
            sample * gain * envelope
        )

        processed.append(
            max(-32768, min(32767, value))
        )

    temporary = path.with_suffix(".tmp.wav")

    with wave.open(str(temporary), "wb") as wav:

        wav.setparams(params)
        wav.writeframes(processed.tobytes())

    temporary.replace(path)

    new_rms = math.sqrt(
        sum(float(x) ** 2 for x in processed)
        / len(processed)
    )

    new_peak = max(abs(x) for x in processed)

    report = {
        "rms_before": 20 * math.log10(rms / 32768),
        "rms_after": 20 * math.log10(
            max(new_rms, 1e-10) / 32768
        ),
        "peak_after": 20 * math.log10(
            max(new_peak, 1e-10) / 32768
        ),
        "gain": gain,
        "samples": len(processed)
    }

    assert len(processed) == len(samples)

    return report

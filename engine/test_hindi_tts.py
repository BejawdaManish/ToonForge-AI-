import wave
from pathlib import Path
from piper import PiperVoice

text = (
    "\u0928\u092e\u0938\u094d\u0924\u0947\u0964 "
    "\u0906\u092a "
    "\u0915\u0948\u0938\u0947 "
    "\u0939\u0948\u0902\u0964"
)

voices = {
    "pratham": "hi_IN-pratham-medium",
    "priyamvada": "hi_IN-priyamvada-medium"
}

folder = Path("outputs/hindi_test")
folder.mkdir(parents=True, exist_ok=True)

for name, model in voices.items():

    print("LOADING:", model)

    voice = PiperVoice.load(
        f"assets/voices/{model}.onnx"
    )

    output = folder / f"{name}.wav"

    with wave.open(str(output), "wb") as wav:
        voice.synthesize_wav(text, wav)

    with wave.open(str(output), "rb") as wav:

        frames = wav.getnframes()
        duration = frames / wav.getframerate()

        print("VOICE:", name)
        print("FRAMES:", frames)
        print("DURATION:", duration)
        print("FILE SIZE:", output.stat().st_size)

        assert frames > 0, "Empty audio"
        assert duration > 0.5, "Audio too short"

        print("VALIDATION: PASSED")

print("TOONFORGE HINDI TTS SUCCESS")
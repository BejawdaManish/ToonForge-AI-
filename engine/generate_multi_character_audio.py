from pathlib import Path

import audio_engine

ROOT = Path(__file__).resolve().parents[1]

# Extend the voice registry for this test only.
audio_engine.MODELS["C"] = (
    audio_engine.MODELS["A"]
)

dialogue = [
    {
        "speaker": "A",
        "text": "Hey guys, AI can do my homework now!",
        "emotion": "happy"
    },
    {
        "speaker": "B",
        "text": "Are you sure that is a good idea?",
        "emotion": "confused"
    },
    {
        "speaker": "C",
        "text": "Can it attend college for me too?",
        "emotion": "happy"
    },
    {
        "speaker": "A",
        "text": "Maybe in the next update!",
        "emotion": "surprised"
    }
]

folder = (
    ROOT / "outputs/universal_audio/multi_test"
)

manifest = audio_engine.generate_audio(
    dialogue,
    folder
)

assert manifest["speakers"] == ["A", "B", "C"]
assert manifest["total_lines"] == 4
assert manifest["total_frames"] > 0
assert manifest["total_cues"] > 0

print("\nTHREE CHARACTER AUDIO SUCCESS")

from voice_registry import (
    load_voices,
    available_voices,
    suggest_voice
)

voices = load_voices()

print("=" * 65)
print("TOONFORGE STUDIO VOICE REGISTRY")
print("=" * 65)

for voice in voices:

    print(
        voice["id"],
        "| LANGUAGE:", voice["language"],
        "| AVAILABLE:", voice["available"]
    )

english = available_voices("en")
hindi = available_voices("hi")

print("=" * 65)
print("TOTAL VOICES:", len(voices))
print("ENGLISH VOICES:", len(english))
print("HINDI VOICES:", len(hindi))

assert len(english) == 2
assert len(hindi) == 2

assert suggest_voice(0, "en") == "en_US-ryan-medium"
assert suggest_voice(1, "en") == "en_US-lessac-medium"

assert suggest_voice(0, "hi") == "hi_IN-pratham-medium"
assert suggest_voice(1, "hi") == "hi_IN-priyamvada-medium"

print("ENGLISH VOICE MAPPING: PASSED")
print("HINDI VOICE MAPPING: PASSED")
print("=" * 65)
print("TOONFORGE VOICE REGISTRY SUCCESS")

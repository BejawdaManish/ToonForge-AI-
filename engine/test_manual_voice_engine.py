from itertools import permutations

from manual_voice_engine import (
    resolve_manual_voices,
    available_piper_voices,
    INDIC_VOICES
)

print("=" * 60)
print("TOONFORGE MANUAL VOICE ENGINE TEST")
print("=" * 60)

passed = 0

suites = [
    ("en", "piper", available_piper_voices("en")),
    ("hi", "piper", available_piper_voices("hi")),
    ("hi", "indic-parler", INDIC_VOICES)
]

for language, backend, voices in suites:

    assert len(voices) >= 2

    count = 0

    for first, second in permutations(sorted(voices), 2):

        mapping = {
            "A": first,
            "B": second
        }

        result = resolve_manual_voices(
            {"voices": mapping},
            language,
            backend
        )

        assert result == mapping

        count += 1
        passed += 1

    print(
        language,
        backend,
        "| VOICES:", len(voices),
        "| COMBINATIONS:", count,
        "| PASSED"
    )

    assert resolve_manual_voices(
        {}, language, backend
    ) is None

invalid_cases = [
    ({"A": "Aman"}, "hi", "indic-parler"),
    ({"A": "Aman", "B": "Aman"}, "hi", "indic-parler"),
    ({"A": "invalid", "B": "Rani"}, "hi", "indic-parler"),
    ({"A": "Aman", "B": "Rani"}, "en", "indic-parler"),
    ({"A": "Aman", "B": "Rani"}, "hi", "piper"),
    ({"A": 123, "B": "Rani"}, "hi", "indic-parler"),
    (["Aman", "Rani"], "hi", "indic-parler"),
    (
        {
            "A": "en_US-ryan-medium",
            "B": "en_US-lessac-medium"
        },
        "hi",
        "piper"
    )
]

for mapping, language, backend in invalid_cases:

    try:
        resolve_manual_voices(
            {"voices": mapping},
            language,
            backend
        )

    except ValueError as error:
        print("INVALID VOICE REJECTED:", error)

    else:
        raise AssertionError("Invalid voice accepted")

print("=" * 60)
print("VALID VOICE COMBINATIONS:", passed)
print("INVALID VOICE TESTS:", len(invalid_cases))
print("AUTOMATIC VOICE COMPATIBILITY: PASSED")
print("FAILED: 0")
print("TOONFORGE MANUAL VOICE ENGINE SUCCESS")

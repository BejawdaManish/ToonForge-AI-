import json
import wave
from pathlib import Path

folder = Path("outputs/hindi_test")

for name in ("pratham", "priyamvada"):

    with wave.open(str(folder / f"{name}.wav"), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()

    data = json.loads(
        (folder / f"{name}_cues.json").read_text(
            encoding="utf-8-sig"
        )
    )

    cues = data["mouthCues"]

    assert duration > 0.5
    assert cues, "Missing mouth cues"

    for cue in cues:
        assert cue["value"] in set("XABCDEFGH"), cue
        assert 0 <= cue["start"] < cue["end"], cue
        assert cue["end"] <= duration + 0.02, cue

    assert any(c["value"] != "X" for c in cues)

    print("=" * 50)
    print("VOICE:", name)
    print("AUDIO DURATION:", duration)
    print("MOUTH CUES:", len(cues))
    print("MOUTH SHAPES:", sorted({c["value"] for c in cues}))
    print("VALIDATION: PASSED")

print("TOONFORGE HINDI LIP SYNC SUCCESS")
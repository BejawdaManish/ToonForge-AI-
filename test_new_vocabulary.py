from engine import __path__
import sys

sys.path.insert(0, "engine")

from protected_hinglish_engine import generate_protected_hinglish

cases = {
    "लेट": "late",
    "सपने": "sapne",
    "असली": "asli",
    "ट्रैफिक": "traffic",
    "तुम्हारा": "tumhara",
    "वो": "woh"
}

for source, expected in cases.items():

    result = generate_protected_hinglish(
        source,
        use_ai=False
    )

    actual = result["text"]

    assert actual == expected, (
        f"{source}: expected {expected}, got {actual}"
    )

    print(f"PASS: {source} -> {actual}")

print("TOTAL TESTS:", len(cases))
print("HINGLISH VOCABULARY VALIDATION SUCCESS")

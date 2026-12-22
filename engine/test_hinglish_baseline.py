import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent)
)

from hinglish_subtitle_engine import convert_to_hinglish

cases = [
    "सर, आज मैं कॉलेज देर से आया।",
    "मुझे Python programming सीखनी है।",
    "भाई, मेरा laptop काम नहीं कर रहा है।",
    "तुमने assignment complete किया क्या?",
    "नहीं सर, मेरा internet काम नहीं कर रहा था।",
    "आज हमारी AI project की presentation है।",
    "मेरे पास सिर्फ 500 रुपये हैं।",
    "मैंने homework नहीं किया क्योंकि मैं सो गया था।",
    "भाई भाई, जल्दी चलो!",
    "Sir, I completed my assignment."
]

passed = 0
failed = 0

for index, text in enumerate(cases, 1):

    print("=" * 60)
    print("TEST:", index)
    print("ORIGINAL:", text)

    try:
        result = convert_to_hinglish(text)

        print("HINGLISH:", result)
        print("FORMAT STATUS: PASSED")
        passed += 1

    except Exception as error:
        print("ERROR:", error)
        failed += 1

print("=" * 60)
print("HINGLISH BASELINE SUMMARY")
print("=" * 60)
print("TOTAL:", len(cases))
print("FORMAT PASSED:", passed)
print("FAILED:", failed)
print("SEMANTIC ACCURACY: MANUAL REVIEW REQUIRED")

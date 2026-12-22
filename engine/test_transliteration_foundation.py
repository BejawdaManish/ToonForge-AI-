from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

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

for index, text in enumerate(cases, 1):

    print("=" * 60)
    print("TEST:", index)
    print("ORIGINAL:", text)

    for scheme in (
        sanscript.ITRANS,
        sanscript.HK,
        sanscript.IAST
    ):
        result = transliterate(
            text,
            sanscript.DEVANAGARI,
            scheme
        )

        print(f"{scheme.upper()}: {result}")

print("=" * 60)
print("TRANSLITERATION COMPARISON COMPLETED")

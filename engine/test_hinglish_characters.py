from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

words = [
    "कहाँ",
    "कृपया",
    "डॉक्टर",
    "कॉलेज",
    "ऑफिस",
    "बॉल",
    "कंप्यूटर",
    "चाहिए",
    "गई",
    "जाएंगे",
    "फ़ोन",
    "ज़िंदगी",
    "ख़ुशी",
    "ग़लत",
    "पढ़ाई",
    "लड़का",
    "चाँद",
    "माँ",
    "हूँ",
    "दुःख",
    "ऋषि",
    "प्रश्न",
    "ज्ञान",
    "क्षमा",
    "ट्रेन",
    "स्कूल"
]

for word in words:

    result = transliterate(
        word,
        sanscript.DEVANAGARI,
        sanscript.ITRANS
    )

    print("=" * 50)
    print("SOURCE:", word)
    print("ITRANS:", result)
    print("ESCAPED:", ascii(result))
    print("ASCII:", result.isascii())

    unsupported = [
        f"U+{ord(char):04X}"
        for char in result
        if not char.isascii()
    ]

    if unsupported:
        print("UNSUPPORTED:", unsupported)

print("=" * 50)
print("CHARACTER DIAGNOSTIC COMPLETED")

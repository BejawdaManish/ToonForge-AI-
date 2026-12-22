from deterministic_hinglish_engine import (
    deterministic_hinglish
)

from hinglish_pronunciation_engine import (
    natural_hinglish
)

cases = [
    "डॉक्टर ने दवाई लेने को कहा।",
    "मेरा कंप्यूटर अचानक बंद हो गया।",
    "तुम कहाँ जा रहे हो?",
    "मुझे तुम्हारी मदद चाहिए।",
    "बच्चे मैदान में खेल रहे हैं।",
    "कल हमारी cricket team जीत गई।",
    "हम कल Hyderabad जाएंगे।",
    "मेरा मोबाइल और लैपटॉप दोनों खराब हैं।",
    "टीचर ने स्टूडेंट को बुलाया।",
    "मुझे नया फोन खरीदना है।",
    "आज स्कूल में क्रिकेट मैच है।",
    "ऑफिस में इंटरनेट नहीं चल रहा है।",
    "तुमने मेरा वीडियो देखा क्या?",
    "यह बहुत अच्छा गेम है।",
    "मेरी बहन ट्रेन से आ रही है।",
    "Python और Java दोनों सीखना जरूरी है।",
    "मुझे तुम्हारी बात समझ नहीं आई।",
    "कल सुबह जल्दी उठना है।",
    "आपका नाम क्या है?",
    "Sir, I completed my assignment."
]

passed = 0
failed = 0

for index, source in enumerate(cases, 1):

    print("=" * 60)
    print("TEST:", index)
    print("SOURCE:", source)

    try:

        before = deterministic_hinglish(source)
        after = natural_hinglish(source)

        print("BEFORE:", before)
        print("AFTER: ", after)

        assert after.isascii()
        assert after.strip()

        passed += 1

        print("FORMAT: PASSED")

    except Exception as error:

        failed += 1
        print("ERROR:", error)

print("=" * 60)
print("NATURAL PRONUNCIATION SUMMARY")
print("=" * 60)
print("TOTAL:", len(cases))
print("PASSED:", passed)
print("FAILED:", failed)
print("PRONUNCIATION: MANUAL REVIEW REQUIRED")

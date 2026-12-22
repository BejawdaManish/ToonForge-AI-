from hinglish_ai_refinement_engine import hybrid_hinglish

import time

cases = [
    "सर, आज मैं कॉलेज देर से आया।",
    "मुझे Python programming सीखनी है।",
    "भाई, मेरा laptop काम नहीं कर रहा है।",
    "नहीं सर, मेरा internet काम नहीं कर रहा था।",
    "डॉक्टर ने दवाई लेने को कहा।",
    "आज स्कूल में क्रिकेट मैच है।",
    "मेरी बहन ट्रेन से आ रही है।",
    "Python और Java दोनों सीखना जरूरी है।",
    "कल सुबह जल्दी उठना है।",
    "आपका नाम क्या है?",
    "मुझे नया फोन खरीदना है।",
    "मुझे तुम्हारी मदद चाहिए।",
    "भाई भाई, जल्दी चलो!",
    "मेरे पास सिर्फ 500 रुपये हैं।",
    "Sir, I completed my assignment."
]

started = time.perf_counter()

hybrid = 0
fallback = 0
deterministic = 0
failed = 0

for index, source in enumerate(cases, 1):

    print("=" * 60)
    print("TEST:", index)
    print("SOURCE:", source)

    try:

        result = hybrid_hinglish(source)

        print("BASELINE:", result["baseline"])
        print("REFINED: ", result["text"])
        print("BACKEND:", result["backend"])
        print("REVIEW:", result["review_required"])

        if result["backend"] == "hybrid":
            hybrid += 1

        elif result["backend"] == "deterministic_fallback":
            fallback += 1
            print("ERROR:", result.get("error"))

        else:
            deterministic += 1

        assert result["text"].isascii()
        assert result["text"].strip()

    except Exception as error:

        failed += 1
        print("FAILED:", error)

print("=" * 60)
print("HYBRID HINGLISH SUMMARY")
print("=" * 60)
print("TOTAL:", len(cases))
print("HYBRID:", hybrid)
print("DETERMINISTIC:", deterministic)
print("FALLBACK:", fallback)
print("FAILED:", failed)
print("EXECUTION TIME:", round(time.perf_counter() - started, 3))
print("LEXICAL ACCURACY: MANUAL REVIEW REQUIRED")

from unified_hinglish_engine import generate_hinglish

import time

cases = [
    "आज स्कूल में क्रिकेट मैच है।",
    "डॉक्टर ने दवाई लेने को कहा।",
    "मुझे तुम्हारी मदद चाहिए।",
    "मेरी बहन ट्रेन से आ रही है।",
    "Python और Java दोनों सीखना जरूरी है।"
]

started = time.perf_counter()

passed = 0
failed = 0

for source in cases:

    print("=" * 60)

    try:

        assert any(
            "\u0900" <= char <= "\u097F"
            for char in source
        ), "Hindi input encoding corrupted"

        result = generate_hinglish(source)

        print("SOURCE:", source)
        print("BASELINE:", result["baseline"])
        print("FINAL:", result["text"])
        print("BACKEND:", result["backend"])
        print("PROTECTED:", result["protected_words"])
        print("UNKNOWN:", result["unknown_words"])
        print("REVIEW:", result["review_required"])
        print("ERROR:", result["error"])

        assert result["total_words"] > 0
        assert result["text"].isascii()
        assert result["text"].strip()
        assert result["backend"] != "deterministic_fallback"

        for report in result["word_reports"]:

            print(
                "WORD:", report["source"],
                "| CANDIDATE:", report["candidate"],
                "| SELECTED:", report["selected"],
                "| STATUS:", report["status"]
            )

        passed += 1
        print("STATUS: PASSED")

    except Exception as error:

        failed += 1
        print("STATUS: FAILED")
        print("ERROR:", error)

print("=" * 60)
print("LIVE INTEGRATION SUMMARY")
print("=" * 60)
print("TOTAL:", len(cases))
print("PASSED:", passed)
print("FAILED:", failed)
print("EXECUTION TIME:", round(time.perf_counter() - started, 3))

if failed:
    raise SystemExit(1)

print("LIVE INTEGRATION SUCCESS")

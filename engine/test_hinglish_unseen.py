from deterministic_hinglish_engine import (
    deterministic_hinglish,
    WORD_OVERRIDES
)

import re
import time

cases = [
    ("नमस्ते दोस्तों, आप कैसे हो?", "namaste doston, aap kaise ho?"),
    ("तुम कहाँ जा रहे हो?", "tum kahan ja rahe ho?"),
    ("मुझे तुम्हारी मदद चाहिए।", "mujhe tumhari madad chahiye."),
    ("आज मौसम बहुत अच्छा है।", "aaj mausam bahut achha hai."),
    ("वह बाजार से सब्जी खरीदने गया।", "vah bazaar se sabzi kharidne gaya."),
    ("बच्चे मैदान में खेल रहे हैं।", "bachche maidan mein khel rahe hain."),
    ("मेरी परीक्षा अगले सप्ताह है।", "meri pariksha agle saptah hai."),
    ("तुम बिल्कुल सही कह रहे हो।", "tum bilkul sahi keh rahe ho."),
    ("कृपया दरवाजा बंद कर दो।", "kripya darwaza band kar do."),
    ("मुझे विश्वास नहीं हो रहा।", "mujhe vishwas nahi ho raha."),
    ("आज शिक्षक बहुत गुस्से में थे।", "aaj shikshak bahut gusse mein the."),
    ("डॉक्टर ने दवाई लेने को कहा।", "doctor ne dawai lene ko kaha."),
    ("मेरा कंप्यूटर अचानक बंद हो गया।", "mera computer achanak band ho gaya."),
    ("क्या तुम्हें chocolate पसंद है?", "kya tumhein chocolate pasand hai?"),
    ("कल हमारी cricket team जीत गई।", "kal hamari cricket team jeet gayi."),
    ("मुझे 250 रुपये वापस चाहिए।", "mujhe 250 rupaye wapas chahiye."),
    ("रुको रुको, मेरी बात सुनो!", "ruko ruko, meri baat suno!"),
    ("मैं तुम्हारा इंतजार कर रहा था।", "main tumhara intezar kar raha tha."),
    ("यह कहानी बहुत मजेदार है।", "yah kahani bahut mazedaar hai."),
    ("हम कल Hyderabad जाएंगे।", "hum kal Hyderabad jayenge."),
]

started = time.perf_counter()

exact = 0
review = 0
failed = 0
unseen = set()

for index, (source, expected) in enumerate(cases, 1):

    print("=" * 60)
    print("TEST:", index)
    print("SOURCE:", source)

    words = re.findall(r"[\u0900-\u0963]+", source)

    unseen.update(
        word for word in words
        if word not in WORD_OVERRIDES
    )

    try:
        actual = deterministic_hinglish(source)

        print("ACTUAL:  ", actual)
        print("EXPECTED:", expected)

        if actual == expected:
            exact += 1
            print("STATUS: EXACT MATCH")
        else:
            review += 1
            print("STATUS: REVIEW REQUIRED")

    except Exception as error:
        failed += 1
        print("STATUS: FAILED")
        print("ERROR:", error)

print("=" * 60)
print("UNSEEN VOCABULARY SUMMARY")
print("=" * 60)
print("TOTAL CASES:", len(cases))
print("UNSEEN WORDS:", len(unseen))
print("EXACT MATCHES:", exact)
print("REVIEW REQUIRED:", review)
print("FAILED:", failed)
print("EXACT MATCH RATE:", round(exact / len(cases) * 100, 2))
print("EXECUTION TIME:", round(time.perf_counter() - started, 4))
print("=" * 60)
print("UNSEEN VOCABULARY:")
print(", ".join(sorted(unseen)))

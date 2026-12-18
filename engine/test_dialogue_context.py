import json
import time

from pathlib import Path

from dialogue_context_engine import (
    DialogueContextEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

engine = DialogueContextEngine

start = time.perf_counter()

CASES = {
    "greeting": [
        "Hello everyone!",
        "Hi there!",
        "Good morning students.",
        "Namaste dosto!",
        "Welcome to the classroom."
    ],

    "farewell": [
        "Goodbye everyone.",
        "See you tomorrow.",
        "Take care.",
        "Phir milenge.",
        "Bye for now."
    ],

    "question": [
        "What are you doing?",
        "Why did you leave?",
        "How does this work?",
        "Can you help me?",
        "Kya kar rahe ho?"
    ],

    "explanation": [
        "Let me explain this.",
        "For example, consider a robot.",
        "The reason is simple.",
        "This means we need more time.",
        "Samjho, this is a computer."
    ],

    "direction": [
        "Look over there.",
        "Turn left.",
        "Come here.",
        "Idhar dekho.",
        "Go there."
    ],

    "agreement": [
        "I agree with you.",
        "Exactly!",
        "You are right.",
        "Bilkul.",
        "Sahi hai."
    ],

    "disagreement": [
        "I disagree with you.",
        "I don't agree.",
        "That's wrong.",
        "That is not correct.",
        "Galat hai."
    ],

    "uncertainty": [
        "I'm not sure.",
        "Maybe tomorrow.",
        "I don't know.",
        "Pata nahi.",
        "Shayad kal."
    ],

    "excitement": [
        "This is amazing!",
        "Awesome!",
        "I have an idea!",
        "Fantastic work!",
        "Bahut badhiya!"
    ],

    "surprise": [
        "I can't believe it!",
        "No way!",
        "This is unexpected.",
        "Oh my god!",
        "Sach mein?"
    ],

    "emphasis": [
        "This is very important.",
        "Remember this.",
        "Pay attention.",
        "You must finish it.",
        "Dhyan do."
    ],

    "apology": [
        "I'm sorry.",
        "Please forgive me.",
        "My mistake.",
        "I apologize.",
        "Maaf karo."
    ],

    "gratitude": [
        "Thank you.",
        "Thanks for helping.",
        "I am grateful.",
        "Shukriya.",
        "Dhanyavaad."
    ],

    "neutral": [
        "I went to college today.",
        "The computer is on the table.",
        "We are building a robot.",
        "The weather is cold.",
        "My laptop is running."
    ]
}

classification_checks = 0
normalization_checks = 0
repeatability_checks = 0
listener_checks = 0
boundary_checks = 0
priority_checks = 0
invalid_checks = 0

results = []

for expected, dialogues in CASES.items():

    for dialogue in dialogues:

        result = engine.classify(dialogue)

        assert result["context"] == expected, (
            dialogue,
            expected,
            result
        )

        classification_checks += 1

        variations = (
            dialogue.upper(),
            dialogue.lower(),
            "  " + dialogue + "  ",
            dialogue.replace(" ", "   ")
        )

        for variation in variations:

            actual = engine.classify(
                variation
            )

            assert (
                actual["context"] == expected
            ), variation

            normalization_checks += 1

        repeated = engine.classify(dialogue)

        assert repeated == result

        repeatability_checks += 1

        listener = engine.classify(
            dialogue,
            role="listener"
        )

        assert (
            listener["context"] == "listening"
        )

        listener_checks += 1

        results.append({
            "dialogue": dialogue,
            "expected": expected,
            "actual": result["context"],
            "status": "passed"
        })

    print("CONTEXT PASSED:", expected)


# Ensure short keywords do not match
# unrelated words.

BOUNDARY_CASES = [
    "This machine is running.",
    "The highway is empty.",
    "She is a highly skilled developer.",
    "The corrector is on the desk.",
    "We are studying history.",
    "The showcase starts tomorrow."
]

for dialogue in BOUNDARY_CASES:

    result = engine.classify(dialogue)

    assert result["context"] == "neutral", (
        dialogue,
        result
    )

    boundary_checks += 1


PRIORITY_CASES = [
    ("Sorry, can you help me?", "apology"),
    ("Thank you, that is amazing!", "gratitude"),
    ("I don't agree, is that correct?", "disagreement"),
    ("Hello, how are you?", "question"),
    ("I can't believe it!", "surprise"),
    ("I'm not sure, what happened?", "uncertainty"),
    ("", "neutral"),
    ("   ", "neutral"),
    ("I don\u2019t know.", "uncertainty")
]

for dialogue, expected in PRIORITY_CASES:

    actual = engine.classify(dialogue)

    assert actual["context"] == expected, (
        dialogue,
        actual
    )

    priority_checks += 1


INVALID_CASES = [
    lambda: engine.classify(None),
    lambda: engine.classify(123),
    lambda: engine.classify(["hello"]),
    lambda: engine.classify(
        "hello",
        role="invalid"
    )
]

for case in INVALID_CASES:

    try:
        case()
    except (ValueError, TypeError):
        invalid_checks += 1
    else:
        raise AssertionError(
            "Invalid input accepted"
        )


tested_contexts = set(CASES)

tested_contexts.add("listening")

assert tested_contexts == set(
    engine.CONTEXTS
)

summary = {
    **engine.statistics(),
    "tested_contexts": len(tested_contexts),
    "classification_checks":
        classification_checks,
    "normalization_checks":
        normalization_checks,
    "repeatability_checks":
        repeatability_checks,
    "listener_checks":
        listener_checks,
    "keyword_boundary_checks":
        boundary_checks,
    "priority_checks":
        priority_checks,
    "invalid_input_checks":
        invalid_checks,
    "total_counted_checks": (
        classification_checks
        + normalization_checks
        + repeatability_checks
        + listener_checks
        + boundary_checks
        + priority_checks
        + invalid_checks
    ),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "dialogue_context_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("DIALOGUE CONTEXT ENGINE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE DIALOGUE CONTEXT SUCCESS")

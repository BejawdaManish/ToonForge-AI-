import re
from difflib import SequenceMatcher


def build_comedy_guidance():

    return {
        "hook": [
            "Introduce an unusual conflict immediately.",
            "Create curiosity without revealing the joke."
        ],
        "setup": [
            "Establish a believable expectation.",
            "Plant information needed for the final joke."
        ],
        "escalation": [
            "Increase comic tension with each response.",
            "Avoid repeating the original premise."
        ],
        "punchline": [
            "Reverse the audience's expectation.",
            "Connect directly to the established setup.",
            "Place the funniest information near the end.",
            "Avoid unrelated twists and explanations.",
            "Never reveal the punchline prematurely.",
            "End immediately after the comic payoff."
        ]
    }


def normalize_dialogue(text):

    return re.sub(
        r"[^a-z0-9\s]",
        "",
        text.lower()
    ).strip()


def detect_premature_punchline(story):

    dialogue = story["dialogue"]

    if len(dialogue) < 2:
        return []

    punchline = normalize_dialogue(
        dialogue[-1]["text"]
    )

    if not punchline:
        return []

    issues = []

    for index, line in enumerate(dialogue[:-1], start=1):

        text = normalize_dialogue(line["text"])

        similarity = SequenceMatcher(
            None, text, punchline
        ).ratio()

        if similarity >= 0.85:
            issues.append(
                f"Line {index} repeats the final punchline"
            )

    return issues

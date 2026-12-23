STORY_BEATS = (
    ("A", "hook",
     "Immediately introduce an unusual situation or conflict."),

    ("B", "setup",
     "Give an interesting response that establishes the premise."),

    ("A", "challenge",
     "Challenge the explanation and increase the tension."),

    ("B", "escalation",
     "Introduce a surprising detail that advances the joke."),

    ("A", "payoff_setup",
     "Create a natural opening for the final comic reversal."),

    ("B", "punchline",
     "Deliver the unexpected punchline and end the story.")
)


def build_story_structure():

    return [
        {
            "line": index,
            "speaker": speaker,
            "beat": beat,
            "instruction": instruction
        }
        for index, (speaker, beat, instruction)
        in enumerate(STORY_BEATS, start=1)
    ]


def validate_story_structure(story):

    dialogue = story.get("dialogue", [])

    if len(dialogue) != len(STORY_BEATS):
        raise ValueError("Expected six narrative beats")

    for index, (speaker, beat, _) in enumerate(STORY_BEATS):

        line = dialogue[index]

        if line.get("speaker") != speaker:
            raise ValueError(
                f"Invalid speaker for narrative beat: {beat}"
            )

        text = line.get("text", "").strip()

        if not text:
            raise ValueError(
                f"Empty narrative beat: {beat}"
            )

    return True

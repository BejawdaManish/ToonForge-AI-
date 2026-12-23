from copy import deepcopy
import json

from spoken_dialogue_validator import validate_spoken_dialogue


REPAIR_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["text"],
    "properties": {
        "text": {"type": "string"}
    }
}


def repair_story_dialogue(
    story,
    model,
    request_model,
    required_punchline
):

    repaired = deepcopy(story)
    dialogue = repaired["dialogue"]

    if len(dialogue) != 6:
        raise ValueError("Expected exactly six dialogues")

    if dialogue[-1]["text"].strip() != required_punchline:
        raise ValueError(
            "Final dialogue must match the planned punchline"
        )

    validate_spoken_dialogue(dialogue[-1]["text"])

    for index, line in enumerate(dialogue[:-1]):

        text = line["text"]

        try:
            validate_spoken_dialogue(text)
            continue

        except ValueError as error:
            reason = str(error)

        print(
            f"REPAIRING LINE {index + 1}:",
            reason
        )

        for attempt in range(1, 3):

            result = request_model(
                model=model,
                system=(
                    "Rewrite only the specified spoken dialogue. "
                    "Use 5 to 9 natural English words. "
                    "Preserve meaning, character and comic setup. "
                    "Do not add labels or stage directions. "
                    "Return only JSON matching the schema."
                ),
                prompt=json.dumps({
                    "story": repaired,
                    "line_number": index + 1,
                    "original_text": text,
                    "validation_error": reason,
                    "required_punchline": required_punchline
                }),
                schema=REPAIR_SCHEMA,
                temperature=0.3
            )

            try:
                replacement = validate_spoken_dialogue(
                    result["text"]
                )

                line["text"] = replacement

                # Prevent outdated subtitles after rewriting.
                line.pop("subtitle_text", None)

                print(
                    f"LINE {index + 1} REPAIR: PASSED"
                )

                break

            except (ValueError, KeyError, TypeError) as error:
                reason = str(error)

        else:
            raise ValueError(
                f"Line {index + 1} repair failed: {reason}"
            )

    total_words = sum(
        len(line["text"].split())
        for line in dialogue
    )

    if total_words > 60:
        raise ValueError(
            f"Story contains {total_words} words; maximum is 60"
        )

    return repaired

from comedy_concept_diversity_engine import select_diverse_concept

import json
from spoken_dialogue_validator import is_valid_spoken_dialogue


PLAN_SCHEMA = {
    "type": "object",
    "required": ["concepts", "selected_index"],
    "properties": {
        "concepts": {
            "type": "array",
            "minItems": 3,
            "maxItems": 3,
            "items": {
                "type": "object",
                "required": [
                    "setup",
                    "conflict",
                    "twist"
                ],
                "properties": {
                    "setup": {"type": "string"},
                    "conflict": {"type": "string"},
                    "twist": {"type": "string"}
                }
            }
        },
        "selected_index": {
            "type": "integer",
            "minimum": 0,
            "maximum": 2
        }
    }
}


PUNCHLINE_SCHEMA = {
    "type": "object",
    "required": ["punchlines", "selected_index"],
    "properties": {
        "punchlines": {
            "type": "array",
            "minItems": 3,
            "maxItems": 3,
            "items": {"type": "string"}
        },
        "selected_index": {
            "type": "integer",
            "minimum": 0,
            "maximum": 2
        }
    }
}


def generate_comedy_plan(
    prompt,
    model,
    request_model,
    excluded=None
):

    print("GENERATING COMEDY CONCEPTS")

    concept_feedback = ""

    for concept_attempt in range(1, 4):

        print("CONCEPT ATTEMPT:", concept_attempt)

        concepts = request_model(
            model=model,
            system="""
    You are a professional comedy concept writer.

    Generate three substantially different comedy concepts.

    Each concept must contain:
    - A relatable setup.
    - A clear conflict.
    - An unexpected comic reversal.

    The comedy must work through dialogue alone.

    Do not require phones, moving props, extra characters,
    or physical actions outside the animation system.

    Avoid predictable endings.
Make every comic reversal concrete and specific.
Do not repeat rejected conflicts and twists.
Avoid vague promises of an unexpected ending.
The twist must explain exactly what makes the joke funny.
    Select the funniest concept using selected_index.
    Return JSON only.
    """,
            prompt=json.dumps({
                "request": prompt,
                "avoid_previous_concepts": excluded or [],
                "previous_feedback": concept_feedback
            }),
            schema=PLAN_SCHEMA,
            temperature=0.85
        )

        options = concepts["concepts"]
        index = concepts["selected_index"]

        if len(options) != 3 or index not in range(3):
            raise ValueError("Invalid comedy concepts")

        try:
            selected = select_diverse_concept(
                options,
                index,
                excluded or []
            )
        except ValueError as error:
            concept_feedback = str(error)
            print("RETRYING COMEDY CONCEPTS:", error)
            continue

        break

    else:
        raise ValueError(
            "No diverse comedy concepts after 3 attempts"
        )

    print("SELECTED CONCEPT:", selected["setup"])
    print("CONFLICT:", selected["conflict"])
    print("TWIST:", selected["twist"])

    print("GENERATING ALTERNATIVE PUNCHLINES")

    valid = []
    punchlines = []
    preferred = 0
    feedback = ""

    for attempt in range(1, 4):

        print("PUNCHLINE ATTEMPT:", attempt)

        result = request_model(
            model=model,
            system="""
You are a professional short-form comedy writer.

Generate exactly three alternative spoken punchlines.

Mandatory requirements:
- Each punchline must contain 3 to 12 words.
- Prefer 5 to 9 words.
- Speaker B delivers the punchline.
- Use natural conversational English.
- Deliver an unexpected comic reversal.
- Directly express the selected concept's twist.
- Connect the punchline to the setup and conflict.
- Avoid unrelated wordplay and forced puns.
- No speaker labels.
- No narration or stage directions.
- No explanations.
- Return JSON only.

Select the funniest valid punchline.
""",
            prompt=json.dumps({
                "request": prompt,
                "concept": selected,
                "previous_feedback": feedback
            }),
            schema=PUNCHLINE_SCHEMA,
            temperature=0.65
        )

        punchlines = result.get("punchlines", [])
        preferred = result.get("selected_index", 0)

        if not isinstance(punchlines, list) or len(punchlines) != 3:
            feedback = "Return exactly three punchlines."
            continue

        valid = [
            index
            for index, text in enumerate(punchlines)
            if is_valid_spoken_dialogue(text)
        ]

        if valid:
            break

        feedback = (
            "Previous punchlines contained invalid spoken dialogue. "
            "Generate three new punchlines of 5 to 9 words. "
            "No speaker labels or stage directions."
        )

        print("RETRYING INVALID PUNCHLINES")

    if not valid:
        raise ValueError(
            "No valid punchlines after 3 attempts"
        )

    if preferred not in valid:
        preferred = valid[0]

    punchline = punchlines[preferred].strip()

    print("SELECTED PUNCHLINE:", punchline)

    return {
        "concepts": options,
        "selected_concept": selected,
        "punchlines": punchlines,
        "selected_punchline": punchline
    }
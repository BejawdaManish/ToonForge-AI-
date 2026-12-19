import json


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
Select the funniest concept using selected_index.
Return JSON only.
""",
        prompt=json.dumps({
            "request": prompt,
            "avoid_previous_concepts": excluded or []
        }),
        schema=PLAN_SCHEMA,
        temperature=0.85
    )

    options = concepts["concepts"]
    index = concepts["selected_index"]

    if len(options) != 3 or index not in range(3):
        raise ValueError("Invalid comedy concepts")

    selected = options[index]

    print("SELECTED CONCEPT:", selected["setup"])
    print("CONFLICT:", selected["conflict"])
    print("TWIST:", selected["twist"])

    print("GENERATING ALTERNATIVE PUNCHLINES")

    result = request_model(
        model=model,
        system="""
Write three different spoken comedy punchlines.

Requirements:
- Each punchline contains 3 to 12 words.
- Speaker B delivers the punchline.
- Use natural conversational English.
- Deliver a surprising reversal.
- Do not explain the joke.
- Do not include stage directions.
- Avoid merely repeating the setup.

Select the strongest punchline using selected_index.
Return JSON only.
""",
        prompt=json.dumps({
            "request": prompt,
            "concept": selected
        }),
        schema=PUNCHLINE_SCHEMA,
        temperature=0.8
    )

    punchlines = result["punchlines"]
    preferred = result["selected_index"]

    if len(punchlines) != 3:
        raise ValueError("Invalid punchline count")

    if preferred not in range(3):
        raise ValueError("Invalid punchline selection")

    valid = [
        index
        for index, text in enumerate(punchlines)
        if isinstance(text, str)
        and 3 <= len(text.split()) <= 12
    ]

    if not valid:
        raise ValueError("No valid punchlines")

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
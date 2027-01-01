import json

from copy import deepcopy

from production_config import ENVIRONMENTS

from production_story_engine import (
    SCHEMA,
)

from production_story_quality_engine import (
    request_model,
)

from multiscene_story_structure import (
    validate_multiscene_story,
)


DIALOGUE_SCHEMA = deepcopy(
    SCHEMA["properties"]["dialogue"]["items"]
)

DIALOGUE_SCHEMA["properties"]["speaker"]["enum"] = [
    "A", "B", "C", "D", "E"
]


MULTISCENE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "version",
        "title",
        "language",
        "characters",
        "scenes",
    ],
    "properties": {
        "version": {
            "type": "string",
            "enum": ["2.0"],
        },
        "title": {
            "type": "string",
        },
        "language": {
            "type": "string",
            "enum": ["en"],
        },
        "characters": {
            "type": "array",
            "minItems": 1,
            "maxItems": 5,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "role"],
                "properties": {
                    "id": {
                        "type": "string",
                        "enum": ["A", "B", "C", "D", "E"],
                    },
                    "role": {
                        "type": "string",
                    },
                },
            },
        },
        "scenes": {
            "type": "array",
            "minItems": 3,
            "maxItems": 5,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "id",
                    "environment",
                    "description",
                    "characters",
                    "dialogue",
                ],
                "properties": {
                    "id": {
                        "type": "string",
                    },
                    "environment": {
                        "type": "string",
                        "enum": list(ENVIRONMENTS),
                    },
                    "description": {
                        "type": "string",
                    },
                    "characters": {
                        "type": "array",
                        "minItems": 1,
                        "maxItems": 5,
                        "items": {
                            "type": "string",
                            "enum": ["A", "B", "C", "D", "E"],
                        },
                    },
                    "dialogue": {
                        "type": "array",
                        "maxItems": 8,
                        "items": DIALOGUE_SCHEMA,
                    },
                },
            },
        },
    },
}


SYSTEM_PROMPT = """
You are a cinematic director for short animated comedy videos.

Create a complete English cartoon story using multiple scenes.

Requirements:

1. Return only JSON matching the supplied schema.
2. Use version 2.0 and language en.
3. Create one to five consistent characters using IDs A through E.
4. Create three to five scenes.
5. Use at least two different supported environments.
6. Maintain character identity and role across every scene.
7. Include only characters present in each scene.
8. Silent visual scenes may contain an empty dialogue list.
9. Every scene must advance the story.
10. Start with an immediate entertaining hook within the first dialogue.
11. Build a clear setup and escalation.
12. Finish with a short unexpected funny punchline. Avoid explaining the joke afterward.
13. Use four to ten short spoken dialogues across the whole story.
14. Use no more than 65 spoken words in total.
15. Each dialogue must contain at most 14 words.
16. Never include stage directions inside spoken dialogue.
17. Describe simple visible actions in scene descriptions.
18. Avoid complicated object manipulation.
19. Use cinematic camera directions:
    - auto for intelligent shot selection.
    - wide to establish the environment.
    - medium for natural conversations.
    - close_up for emotions and punchlines.
    - reaction for expressive responses.
    - ots for conversations between characters.
    - side or rear when appropriate in multi-character scenes.
    - Avoid repeating the same camera unnecessarily.
20. Assign sequential scene IDs such as scene_001.
"""


def generate_multiscene_story(
    prompt,
    model="qwen2.5:7b",
    attempts=3,
):

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Story prompt is required")

    error = ""

    for attempt in range(1, attempts + 1):

        print("GENERATION ATTEMPT:", attempt)

        request_prompt = prompt.strip()

        if error:
            request_prompt += (
                "\nCorrect the previous validation error: "
                + error
            )

        try:

            story = request_model(
                model,
                SYSTEM_PROMPT,
                request_prompt,
                MULTISCENE_SCHEMA,
                temperature=0.5,
            )

            if isinstance(story, str):
                story = json.loads(story)

            report = validate_multiscene_story(story)

            if story["language"] != "en":
                raise ValueError("Expected English story")

            if not 3 <= report["scenes"] <= 5:
                raise ValueError("Expected three to five scenes")

            if len(report["environments"]) < 2:
                raise ValueError(
                    "At least two environments are required"
                )

            if not 4 <= report["dialogues"] <= 10:
                raise ValueError(
                    "Expected four to ten total dialogues"
                )

            if report["words"] > 65:
                raise ValueError("Story exceeds 65 words")

            speakers = {
                line["speaker"]
                for scene in story["scenes"]
                for line in scene["dialogue"]
            }

            declared = {
                character["id"]
                for character in story["characters"]
            }

            if not speakers or not speakers <= declared:
                raise ValueError("Invalid speaking characters")

            appearing = {
                actor
                for scene in story["scenes"]
                for actor in scene["characters"]
            }

            if appearing != declared:
                raise ValueError("Every character must appear")

            report["attempts"] = attempt
            report["model"] = model

            return story, report

        except (ValueError, KeyError, TypeError) as exc:

            error = str(exc)

            print("VALIDATION ERROR:", error)

    raise RuntimeError(
        "Multi-scene generation failed: " + error
    )

from comedy_planning_engine import generate_comedy_plan
from copy import deepcopy
from spoken_dialogue_validator import validate_spoken_dialogue
import re
import json

from difflib import SequenceMatcher
from urllib.request import Request, urlopen


CRITERIA = [
    "natural_english",
    "opening_hook",
    "comedy",
    "originality",
    "dialogue_progression",
    "punchline",
    "character_consistency"
]


REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "scores",
        "issues",
        "rewrite_instructions"
    ],
    "properties": {
        "scores": {
            "type": "object",
            "additionalProperties": False,
            "required": CRITERIA,
            "properties": {
                criterion: {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10
                }
                for criterion in CRITERIA
            }
        },
        "issues": {
            "type": "array",
            "items": {"type": "string"}
        },
        "rewrite_instructions": {
            "type": "string"
        }
    }
}


def request_model(
    model,
    system,
    prompt,
    schema,
    temperature=0.7
):

    payload = {
        "model": model,
        "stream": False,
        "format": schema,
        "messages": [
            {
                "role": "system",
                "content": system
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "options": {
            "temperature": temperature,
            "num_predict": 1500,
            "num_ctx": 4096
        }
    }

    request = Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        }
    )

    with urlopen(request, timeout=240) as response:

        result = json.load(response)

    return json.loads(
        result["message"]["content"]
    )


def detect_repetition(story):

    dialogue = story["dialogue"]

    issues = []

    normalized = [
        re.sub(
            r"[^a-z0-9 ]",
            "",
            line["text"].lower()
        ).strip()
        for line in dialogue
    ]

    for i in range(len(normalized)):

        for j in range(i + 1, len(normalized)):

            similarity = SequenceMatcher(
                None,
                normalized[i],
                normalized[j]
            ).ratio()

            if similarity >= 0.78:

                issues.append(
                    f"Lines {i + 1} and {j + 1} "
                    "are too similar"
                )

    return issues


def review_story(story, prompt, model):

    system = """
You are a strict editor of short animated comedy videos.

Evaluate the supplied story honestly.

Score each criterion from 0 to 10.

A score of 5 means average.
A score of 7 means good.
A score of 9 means exceptional.

Reject:
- Robotic or unnatural English.
- Missing articles and broken grammar.
- Repeated questions or repeated information.
- Predictable endings.
- Punchlines that merely restate the premise.
- Characters speaking without distinct personalities.
- Jokes requiring lengthy explanations.

The final dialogue must deliver a genuine comic twist.

Do not reward a story merely because its JSON is valid.

Return only JSON matching the review schema.
"""

    review = request_model(
        model=model,
        system=system,
        prompt=json.dumps({
            "original_request": prompt,
            "story": story
        }),
        schema=REVIEW_SCHEMA,
        temperature=0.2
    )

    scores = review["scores"]

    for criterion in CRITERIA:

        value = scores[criterion]

        if type(value) is not int or not 0 <= value <= 10:

            raise ValueError(
                f"Invalid review score: {criterion}"
            )

    repetition = detect_repetition(story)

    review["issues"].extend(repetition)

    if repetition:

        scores["dialogue_progression"] = min(
            scores["dialogue_progression"], 4
        )

    review["quality_score"] = round(
        sum(scores[key] for key in CRITERIA)
        / (len(CRITERIA) * 10) * 100,
        2
    )

    review["approved"] = (
        review["quality_score"] >= 80
        and min(scores.values()) >= 7
        and not repetition
    )

    return review

def generate_quality_story(
    prompt,
    config,
    schema,
    validator
):

    system = """
You are an English comedy dialogue writer.

Build a six-line conversation around the supplied
comedy concept and approved punchline.

Requirements:
- Exactly six dialogue lines.
- Speakers alternate A, B, A, B, A, B.
- A is the first requested character.
- B is the second requested character.
- Each dialogue contains 3 to 12 words.
- Maximum 60 spoken words.
- Natural conversational English.
- Every line advances the joke.
- No repeated questions.
- No narration or stage directions.
- Use only the requested environment.
- Characters remain standing.
- The sixth dialogue must exactly match
  the supplied punchline.
- Make the first five lines establish
  why the final punchline is funny.
- Return only JSON matching the schema.
"""

    generation_schema = deepcopy(schema)

    dialogue_schema = (
        generation_schema["properties"]["dialogue"]
    )

    dialogue_schema["minItems"] = 6
    dialogue_schema["maxItems"] = 6

    history = []
    used_stories = set()
    excluded_concepts = []

    best = None
    feedback = ""
    plan = None

    max_attempts = 6

    config.prepare()

    report_path = (
        config.reports / "story_quality_report.json"
    )

    candidate_path = (
        config.reports / "best_story_candidate.json"
    )

    candidate_path.unlink(missing_ok=True)

    for attempt in range(1, max_attempts + 1):

        print("=" * 60)
        print("STORY QUALITY ATTEMPT:", attempt)
        print("=" * 60)

        try:

            # Generate a fresh concept every two attempts.

            if plan is None or attempt in (3, 5):

                plan = generate_comedy_plan(
                    prompt=prompt,
                    model=config.model,
                    request_model=request_model,
                    excluded=excluded_concepts
                )

                excluded_concepts.append(
                    plan["selected_concept"]
                )

                feedback = ""

            request_prompt = json.dumps({
                "original_request": prompt,
                "concept": plan["selected_concept"],
                "required_punchline":
                    plan["selected_punchline"],
                "revision_feedback": feedback
            })

            story = request_model(
                model=config.model,
                system=system,
                prompt=request_prompt,
                schema=generation_schema,
                temperature=0.7
            )

            # Preserve the selected punchline before validation.
            dialogue = story["dialogue"]

            if len(dialogue) == 6:
                dialogue[-1]["text"] = plan["selected_punchline"]

            validator(story, config.language)

            for line in dialogue:
                validate_spoken_dialogue(line["text"])

            if len(dialogue) != 6:
                raise ValueError(
                    "Expected exactly six dialogues"
                )

            if dialogue[0]["speaker"] != "A":
                raise ValueError(
                    "Speaker A must start"
                )

            if (
                dialogue[-1]["text"].strip()
                != plan["selected_punchline"]
            ):
                raise ValueError(
                    "Final dialogue must exactly match "
                    "the selected punchline"
                )

            lengths = [
                len(line["text"].split())
                for line in dialogue
            ]

            if any(
                length < 3 or length > 12
                for length in lengths
            ):
                raise ValueError(
                    "Each dialogue requires 3 to 12 words"
                )

            if sum(lengths) > 60:
                raise ValueError(
                    "Maximum 60 spoken words"
                )

            signature = tuple(
                re.sub(
                    r"[^a-z0-9 ]",
                    "",
                    line["text"].lower()
                ).strip()
                for line in dialogue
            )

            if signature in used_stories:

                plan = None

                raise ValueError(
                    "Duplicate story rejected"
                )

            used_stories.add(signature)

            review = review_story(
                story,
                prompt,
                config.model
            )

        except (ValueError, KeyError, TypeError) as error:

            feedback = str(error)

            history.append({
                "attempt": attempt,
                "error": feedback
            })

            print("VALIDATION FAILED:", error)

            continue

        candidate = {
            "attempt": attempt,
            "plan": plan,
            "story": story,
            "review": review
        }

        history.append(candidate)

        if (
            best is None
            or review["quality_score"]
            > best["review"]["quality_score"]
        ):

            best = candidate

            temporary = candidate_path.with_suffix(".tmp")

            temporary.write_text(
                json.dumps(best, indent=4),
                encoding="utf-8"
            )

            temporary.replace(candidate_path)

        for criterion, score in review["scores"].items():

            print(
                criterion.upper(),
                ":",
                f"{score}/10"
            )

        print(
            "STORY QUALITY SCORE:",
            review["quality_score"]
        )

        if review["approved"]:

            print("STORY QUALITY APPROVED")

            return story, {
                "episode": config.episode_id,
                "status": "PASSED",
                "attempts": attempt,
                "quality_score":
                    review["quality_score"],
                "review": review,
                "plan": plan,
                "history": history
            }

        feedback = json.dumps({
            "previous_story": story,
            "issues": review["issues"],
            "instructions":
                review["rewrite_instructions"]
        })

        print("STORY REQUIRES REWRITE")

        if review["scores"]["punchline"] < 7:

            print("WEAK PUNCHLINE: REPLANNING")

            plan = None

    report = {
        "episode": config.episode_id,
        "status": "FAILED",
        "attempts": max_attempts,
        "best_candidate": best,
        "history": history
    }

    temporary = report_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(report_path)

    if best is not None:

        print(
            "BEST QUALITY SCORE:",
            best["review"]["quality_score"]
        )

        print("BEST CANDIDATE:", candidate_path)
        print("MANUAL REVIEW REQUIRED")

    raise RuntimeError(
        f"Story quality threshold not achieved "
        f"after {max_attempts} attempts"
    )
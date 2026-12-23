QUALITY_WEIGHTS = {
    "natural_english": 15,
    "opening_hook": 15,
    "comedy": 15,
    "originality": 10,
    "dialogue_progression": 10,
    "punchline": 20,
    "character_consistency": 5,
    "emotional_suitability": 5,
    "performance_suitability": 5
}

CRITICAL_CRITERIA = (
    "natural_english",
    "opening_hook",
    "punchline"
)


def evaluate_quality(scores, repetition=None, premature=None):

    if set(scores) != set(QUALITY_WEIGHTS):
        raise ValueError("Invalid quality score criteria")

    scores = dict(scores)

    for criterion, value in scores.items():

        if type(value) is not int or not 0 <= value <= 10:
            raise ValueError(
                f"Invalid review score: {criterion}"
            )

    repetition = repetition or []
    premature = premature or []

    if repetition:
        scores["dialogue_progression"] = min(
            scores["dialogue_progression"], 4
        )

    if premature:
        scores["punchline"] = min(
            scores["punchline"], 4
        )

    quality_score = round(
        sum(
            scores[key] * weight
            for key, weight in QUALITY_WEIGHTS.items()
        ) / 10,
        2
    )

    rejection_reasons = []

    if quality_score < 80:
        rejection_reasons.append(
            "Overall quality score below 80"
        )

    for criterion, value in scores.items():

        minimum = 8 if criterion in CRITICAL_CRITERIA else 7

        if value < minimum:
            rejection_reasons.append(
                f"{criterion}: {value}/10 below required {minimum}/10"
            )

    rejection_reasons.extend(repetition)
    rejection_reasons.extend(premature)

    return {
        "scores": scores,
        "quality_score": quality_score,
        "approved": not rejection_reasons,
        "rejection_reasons": rejection_reasons,
        "weights": dict(QUALITY_WEIGHTS)
    }

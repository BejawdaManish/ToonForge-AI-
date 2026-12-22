import re

from difflib import SequenceMatcher

from deterministic_hinglish_engine import (
    WORD_OVERRIDES
)

from hinglish_pronunciation_engine import (
    LOANWORDS,
    COMMON_PRONUNCIATIONS,
    refine_word
)


PROTECTED_WORDS = {
    **WORD_OVERRIDES,
    **LOANWORDS,
    **COMMON_PRONUNCIATIONS,

    "आ": "aa",
    "लेने": "lene",
    "क्रिकेट": "cricket",
    "मैच": "match",
    "सीखना": "seekhna",
    "उठना": "uthna",
    "खरीदना": "kharidna",
    "आपका": "aapka",
}


ROMAN_WORD = re.compile(r"[A-Za-z]+")


def normalize_comparison(word):

    word = word.lower()

    replacements = [
        ("aa", "a"),
        ("ee", "i"),
        ("oo", "u"),
        ("w", "v"),
        ("z", "j"),
    ]

    for old, new in replacements:
        word = word.replace(old, new)

    return word


def validate_word(source, candidate):

    baseline = refine_word(source)

    if source in PROTECTED_WORDS:

        expected = PROTECTED_WORDS[source]

        return {
            "source": source,
            "candidate": candidate,
            "selected": expected,
            "status": "protected",
            "review_required": False
        }

    if (
        not isinstance(candidate, str)
        or not ROMAN_WORD.fullmatch(candidate)
    ):

        return {
            "source": source,
            "candidate": candidate,
            "selected": baseline,
            "status": "invalid_candidate",
            "review_required": True
        }

    original = normalize_comparison(baseline)
    proposed = normalize_comparison(candidate)

    similarity = SequenceMatcher(
        None,
        original,
        proposed
    ).ratio()

    if candidate.lower() == baseline.lower():

        status = "unchanged"
        selected = baseline

    elif similarity < 0.70:

        status = "rejected"
        selected = baseline

    else:

        status = "review_candidate"
        selected = baseline

    return {
        "source": source,
        "candidate": candidate,
        "selected": selected,
        "status": status,
        "similarity": round(similarity, 4),
        "review_required": True
    }


def validate_refinements(refinements):

    if not isinstance(refinements, dict):
        raise ValueError("Invalid refinement mapping")

    selected = {}
    reports = []

    for source, candidate in refinements.items():

        result = validate_word(
            source,
            candidate
        )

        selected[source] = result["selected"]

        reports.append(result)

    return {
        "words": selected,
        "reports": reports,
        "total": len(reports),
        "protected": sum(
            item["status"] == "protected"
            for item in reports
        ),
        "rejected": sum(
            item["status"] in (
                "rejected",
                "invalid_candidate"
            )
            for item in reports
        ),
        "review_required": any(
            item["review_required"]
            for item in reports
        )
    }

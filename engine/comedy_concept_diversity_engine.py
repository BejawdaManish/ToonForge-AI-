import re
from difflib import SequenceMatcher


def normalize_text(text):
    return " ".join(
        re.findall(r"[a-z0-9]+", text.lower())
    )


def concept_similarity(first, second):

    similarities = []

    for field in ("setup", "conflict", "twist"):

        left = normalize_text(first.get(field, ""))
        right = normalize_text(second.get(field, ""))

        if not left or not right:
            similarities.append(0.0)
            continue

        similarities.append(
            SequenceMatcher(None, left, right).ratio()
        )

    return (
        similarities[0] * 0.20
        + similarities[1] * 0.30
        + similarities[2] * 0.50
    )


def is_repeated_concept(concept, excluded, threshold=0.80):

    return any(
        concept_similarity(concept, previous) >= threshold
        for previous in excluded
    )


def select_diverse_concept(concepts, selected_index, excluded):

    if not concepts:
        raise ValueError("No comedy concepts available")

    if type(selected_index) is not int:
        raise ValueError("Invalid concept index")

    if not 0 <= selected_index < len(concepts):
        raise ValueError("Invalid concept index")

    order = [selected_index] + [
        index for index in range(len(concepts))
        if index != selected_index
    ]

    for index in order:

        concept = concepts[index]

        if not all(
            isinstance(concept.get(field), str)
            and concept[field].strip()
            for field in ("setup", "conflict", "twist")
        ):
            continue

        if not is_repeated_concept(concept, excluded):
            return concept

    raise ValueError(
        "All comedy concepts are invalid or repeat rejected concepts"
    )

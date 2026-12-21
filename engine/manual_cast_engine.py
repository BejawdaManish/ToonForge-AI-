def resolve_manual_cast(story, library):

    assignments = story.get("cast")

    if assignments is None:
        return None

    if not isinstance(assignments, dict):
        raise ValueError("Invalid character assignment")

    if set(assignments) != {"A", "B"}:
        raise ValueError("Both speakers require characters")

    for speaker, character_id in assignments.items():

        if not isinstance(character_id, str):
            raise ValueError("Invalid character ID")

        if character_id not in library:
            raise ValueError(
                f"Unknown character: {character_id}"
            )

    if assignments["A"] == assignments["B"]:
        raise ValueError("Characters must be distinct")

    return [
        {
            "id": assignments[speaker],
            "matched_role": "manual"
        }
        for speaker in ("A", "B")
    ]

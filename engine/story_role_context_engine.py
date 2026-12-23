ENVIRONMENT_CONTEXTS = {
    "living_room": ("parent", "child"),
    "classroom": ("teacher", "student"),
    "street": ("traveller", "pedestrian"),
    "park": ("athlete", "friend"),
    "office": ("manager", "employee"),
    "restaurant": ("waiter", "customer"),
    "bedroom": ("older sibling", "younger sibling"),
    "gaming_room": ("competitive gamer", "casual gamer")
}


def build_role_context():

    return {
        "environment_defaults": {
            environment: {
                "A": roles[0],
                "B": roles[1]
            }
            for environment, roles
            in ENVIRONMENT_CONTEXTS.items()
        },
        "instructions": [
            "Identify the two characters requested by the user.",
            "Explicit user-requested roles override environment defaults.",
            "Preserve the requested character order.",
            "Give each speaker a distinct personality and motivation.",
            "Keep character identities consistent throughout the story.",
            "Use vocabulary appropriate to each character.",
            "Maintain a believable relationship between speakers.",
            "Never switch character identities during dialogue.",
            "Speaker B must deliver the final punchline."
        ]
    }

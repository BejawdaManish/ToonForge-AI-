from hashlib import sha256


class IntelligentGestureVariationEngine:

    ALTERNATIVES = {
        "neutral": (
            "conversational",
            "explaining",
            "open_palms"
        ),
        "explanation": (
            "explaining",
            "conversational",
            "open_palms"
        ),
        "question": (
            "open_palms",
            "shrug"
        ),
        "uncertainty": (
            "shrug",
            "open_palms"
        ),
        "emphasis": (
            "emphatic",
            "explaining"
        ),
        "excitement": (
            "celebration",
            "raised_hands"
        )
    }

    @classmethod
    def select(
        cls,
        mapping,
        dialogue,
        personality,
        event_id,
        available_gestures,
        role="speaker",
        enabled=True,
        previous_gesture=None
    ):

        result = dict(mapping)

        if not enabled or role != "speaker":
            return result

        if event_id is None:
            return result

        context = mapping["context"]
        original = mapping["selected_gesture"]

        available = set(available_gestures)

        alternatives = cls.ALTERNATIVES.get(
            context, (original,)
        )

        candidates = tuple(
            gesture
            for gesture in dict.fromkeys(
                (original, *alternatives)
            )
            if gesture in available
        )

        if not candidates:
            return result

        if previous_gesture in candidates and len(candidates) > 1:

            candidates = tuple(
                gesture
                for gesture in candidates
                if gesture != previous_gesture
            )

        seed = repr((
            personality,
            dialogue,
            event_id
        )).encode("utf-8")

        digest = sha256(seed).digest()

        index = int.from_bytes(
            digest[:8], "big"
        ) % len(candidates)

        selected = candidates[index]

        result["selected_gesture"] = selected
        result["using_fallback"] = False

        result["gesture_variation"] = {
            "original": original,
            "selected": selected,
            "changed": selected != original,
            "candidates": len(candidates)
        }

        return result

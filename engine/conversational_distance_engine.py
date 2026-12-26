import math


class ConversationalDistanceEngine:

    PREFERENCES = {
        "energetic": 0.85,
        "friendly": 0.90,
        "adventurous": 0.95,
        "confident": 1.00,
        "intelligent": 1.00,
        "calm": 1.10,
        "strict": 1.15
    }

    MINIMUM_GAP = 0.35
    MAXIMUM_GAP = 0.85
    REFERENCE_HEIGHT = 3.5

    @classmethod
    def calculate(
        cls,
        left_personality,
        right_personality,
        left_height,
        right_height
    ):

        heights = [
            float(left_height),
            float(right_height)
        ]

        if not all(
            math.isfinite(h) and h > 0
            for h in heights
        ):
            raise ValueError("Invalid character height")

        left = cls.PREFERENCES.get(
            left_personality, 1.0
        )

        right = cls.PREFERENCES.get(
            right_personality, 1.0
        )

        personality_factor = (left + right) / 2

        geometry_factor = max(
            0.8,
            min(
                1.2,
                sum(heights) / 2 / cls.REFERENCE_HEIGHT
            )
        )

        preferred_gap = (
            0.60
            * personality_factor
            * geometry_factor
        )

        gap = max(
            cls.MINIMUM_GAP,
            min(cls.MAXIMUM_GAP, preferred_gap)
        )

        return {
            "gap": gap,
            "personality_factor": personality_factor,
            "geometry_factor": geometry_factor
        }

import math


class ObjectReachabilityEngine:

    PROFILE_VERSION = 1

    MINIMUM_ELBOW_ANGLE = 5.0
    MAXIMUM_ELBOW_ANGLE = 145.0

    TOLERANCE = .0001

    @staticmethod
    def vector(value):

        result = tuple(float(v) for v in value)

        if len(result) != 3 or not all(
            math.isfinite(v) for v in result
        ):
            raise ValueError("Invalid position")

        return result

    @classmethod
    def evaluate(cls, arm, target):

        shoulder = cls.vector(arm["shoulder"])
        target = cls.vector(target)

        upper = float(arm["upper_arm_length"])
        lower = float(arm["forearm_length"])

        if not all(
            math.isfinite(v) and v > 0
            for v in (upper, lower)
        ):
            raise ValueError("Invalid arm lengths")

        distance = math.dist(shoulder, target)

        def reach(angle):

            return math.sqrt(
                upper ** 2
                + lower ** 2
                + 2 * upper * lower
                * math.cos(math.radians(angle))
            )

        minimum = reach(cls.MAXIMUM_ELBOW_ANGLE)
        maximum = reach(cls.MINIMUM_ELBOW_ANGLE)

        reachable = (
            minimum - cls.TOLERANCE
            <= distance
            <= maximum + cls.TOLERANCE
        )

        reason = None

        if distance > maximum + cls.TOLERANCE:
            reason = "target_too_far"

        elif distance < minimum - cls.TOLERANCE:
            reason = "target_too_close"

        cosine = (
            distance ** 2
            - upper ** 2
            - lower ** 2
        ) / (2 * upper * lower)

        elbow_angle = math.degrees(
            math.acos(max(-1.0, min(1.0, cosine)))
        )

        return {
            "profile_version": cls.PROFILE_VERSION,
            "target": target,
            "distance": distance,
            "minimum_reach": minimum,
            "maximum_reach": maximum,
            "reachable": reachable,
            "elbow_angle": (
                elbow_angle if reachable else None
            ),
            "reason": reason
        }

    @classmethod
    def evaluate_actor(cls, proportions, target):

        results = {
            side: cls.evaluate(arm, target)
            for side, arm in proportions["arms"].items()
        }

        candidates = [
            side for side, result in results.items()
            if result["reachable"]
        ]

        preferred = min(
            candidates,
            key=lambda side: abs(
                results[side]["elbow_angle"] - 75.0
            )
        ) if candidates else None

        return {
            "actor": proportions["actor"],
            "target": cls.vector(target),
            "reachable": bool(candidates),
            "reachable_hands": candidates,
            "preferred_hand": preferred,
            "arms": results,
            "geometry_modified": False
        }

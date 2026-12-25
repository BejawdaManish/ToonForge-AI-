
import math

from locomotion_safety_layout import (
    LocomotionSafetyLayout
)


class MultiCharacterSafetyLayout:

    def __init__(
        self,
        safety_gap=0.25,
        numerical_margin=0.001
    ):

        self.layout = LocomotionSafetyLayout(
            safety_gap
        )

        self.numerical_margin = float(
            numerical_margin
        )

        if (
            not math.isfinite(self.numerical_margin)
            or self.numerical_margin < 0
        ):
            raise ValueError("Invalid numerical margin")

    def calculate(self, trajectories, actor_order):

        actor_order = list(actor_order)

        if not actor_order:
            raise ValueError("Missing actors")

        if len(set(actor_order)) != len(actor_order):
            raise ValueError("Duplicate actors")

        if set(actor_order) != set(trajectories):
            raise ValueError("Actor mismatch")

        offsets = {}
        comparisons = []

        for index, aid in enumerate(actor_order):

            offset = 0.0

            for previous in actor_order[:index]:

                result = self.layout.required_offset(
                    trajectories[previous],
                    trajectories[aid]
                )

                required = max(
                    0.0,
                    self.layout.safety_gap
                    - result["minimum_original_gap"]
                    + offsets[previous]
                )

                if required > 0:
                    required += self.numerical_margin

                offset = max(offset, required)

                comparisons.append({
                    "left_actor": previous,
                    "right_actor": aid,
                    "minimum_original_gap":
                        result["minimum_original_gap"],
                    "closest_frame":
                        result["closest_frame"],
                    "required_offset": required
                })

            offsets[aid] = offset

        center = (
            min(offsets.values())
            + max(offsets.values())
        ) / 2.0

        offsets = {
            aid: value - center
            for aid, value in offsets.items()
        }

        return {
            "offsets": offsets,
            "comparisons": comparisons,
            "actors": len(actor_order),
            "pair_checks": len(comparisons),
            "correction_required": any(
                abs(value) > 1e-9
                for value in offsets.values()
            ),
            "safety_gap": self.layout.safety_gap
        }

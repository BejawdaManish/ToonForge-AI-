import math


class FullBodyGestureCoordinator:

    ROLE_WEIGHTS = {
        "speaker": 0.0,
        "listener": 0.35,
        "idle": 1.0
    }

    def __init__(self, transition_duration=0.35):

        self.transition_duration = float(
            transition_duration
        )

        if (
            not math.isfinite(self.transition_duration)
            or self.transition_duration <= 0
        ):
            raise ValueError("Invalid transition duration")

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        return value ** 3 * (
            10.0 - 15.0 * value + 6.0 * value ** 2
        )

    def evaluate(
        self,
        role,
        mode,
        progress,
        gesture_activity=0.0,
        dialogue_clearance=1.0
    ):

        if role not in self.ROLE_WEIGHTS:
            raise ValueError("Invalid dialogue role")

        if mode not in ("stand", "walk", "turn"):
            raise ValueError("Invalid movement mode")

        for value in (
            progress,
            gesture_activity,
            dialogue_clearance
        ):

            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Invalid coordination input")

        role_weight = self.ROLE_WEIGHTS[role]

        available = (
            role_weight
            * (1.0 - self.smooth(gesture_activity))
            * self.smooth(dialogue_clearance)
        )

        envelope = (
            self.smooth(progress / 0.15)
            * self.smooth((1.0 - progress) / 0.15)
        )

        weight = available * envelope

        result = {
            "role": role,
            "mode": mode,
            "gesture_activity": gesture_activity,
            "arm_weight": 0.0,
            "torso_weight": 0.0,
            "head_weight": 0.0,
            "preserve_root": True,
            "preserve_pelvis": True,
            "preserve_feet": True,
            "preserve_facial_animation": True
        }

        if mode == "walk":

            result["arm_weight"] = weight
            result["torso_weight"] = weight * 0.4

        elif mode == "turn":

            result["torso_weight"] = weight * 0.35
            result["head_weight"] = weight * 0.5

        return result

    def dialogue_clearance(
        self,
        actor_id,
        time,
        timeline
    ):

        if not math.isfinite(time) or time < 0:
            raise ValueError("Invalid dialogue time")

        clearance = 1.0

        for line in timeline:

            if line["speaker"] != actor_id:
                continue

            start = float(line["start"])
            end = float(line["end"])

            if start <= time <= end:
                return 0.0

            distance = min(
                abs(time - start),
                abs(time - end)
            )

            clearance = min(
                clearance,
                distance / self.transition_duration
            )

        return max(0.0, min(1.0, clearance))

    def smooth_weights(self, weights, fps):

        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid frame rate")

        if not weights:
            return {}

        frames = sorted(weights)

        if frames != list(range(frames[0], frames[-1] + 1)):
            raise ValueError("Non-contiguous animation frames")

        for value in weights.values():

            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Invalid transition weight")

        result = dict(weights)

        maximum_step = 1.0 / (
            self.transition_duration * fps
        )

        # Forward pass: limit increasing influence.

        for previous, current in zip(
            frames, frames[1:]
        ):

            result[current] = min(
                result[current],
                result[previous] + maximum_step
            )

        # Backward pass: anticipate decreasing influence.

        for current, following in zip(
            reversed(frames[:-1]),
            reversed(frames[1:])
        ):

            result[current] = min(
                result[current],
                result[following] + maximum_step
            )

        # Quintic shaping without exceeding permission.

        for frame in frames:

            value = result[frame]

            result[frame] = min(
                weights[frame],
                value,
                self.smooth(value)
            )

        return result

    def resolve_overlay(self, joint, baseline, requested):

        from rotation_composition_engine import (
            RotationCompositionEngine
        )

        limits = {
            "shoulder": (1.40,) * 3,
            "elbow": (2.10,) * 3,
            "wrist": (0.70,) * 3,
            "torso": tuple(map(math.radians, (10, 10, 25))),
            "head": tuple(map(math.radians, (25, 20, 45)))
        }

        if joint not in limits:
            raise ValueError("Unknown gesture joint")

        result = RotationCompositionEngine.compose(
            base=tuple(baseline),
            primary=tuple(requested),
            secondary=(0.0, 0.0, 0.0),
            limits=limits[joint]
        )

        for original, actual, limit in zip(
            baseline,
            result["rotation"],
            limits[joint]
        ):

            if not (
                min(-limit, original) - 1e-9
                <= actual
                <= max(limit, original) + 1e-9
            ):

                raise RuntimeError(
                    "Gesture rotation limit exceeded"
                )

        return result

    def statistics(self):

        return {
            "dialogue_aware": True,
            "gesture_activity_aware": True,
            "smooth_movement_envelope": True,
            "independent_channel_weights": True,
            "lower_body_protection": True,
            "blender_independent": True
        }

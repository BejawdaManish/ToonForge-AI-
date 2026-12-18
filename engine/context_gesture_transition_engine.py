import math


class ContextGestureTransitionEngine:

    @staticmethod
    def weight(progress):

        if not math.isfinite(progress):

            raise ValueError(
                "Invalid transition progress"
            )

        p = max(0.0, min(1.0, progress))

        return p ** 3 * (
            p * (6 * p - 15) + 10
        )

    @classmethod
    def blend(
        cls,
        outgoing,
        incoming,
        progress,
        limits
    ):

        if not outgoing:

            raise ValueError("Empty pose")

        if (
            set(outgoing) != set(incoming)
            or set(outgoing) != set(limits)
        ):

            raise ValueError(
                "Incompatible pose controllers"
            )

        weight = cls.weight(progress)

        rotations = {}

        for name in outgoing:

            a = outgoing[name]
            b = incoming[name]

            limit = limits[name]

            if (
                not math.isfinite(limit)
                or limit <= 0
            ):

                raise ValueError(
                    "Invalid joint limit"
                )

            if len(a) != 3 or len(b) != 3:

                raise ValueError(
                    "Invalid rotation dimensions"
                )

            if not all(
                math.isfinite(v)
                for v in (*a, *b)
            ):

                raise ValueError(
                    "Non-finite rotation"
                )

            if any(
                abs(v) > limit + 1e-9
                for v in (*a, *b)
            ):

                raise ValueError(
                    "Input pose exceeds joint limit"
                )

            rotations[name] = tuple(
                max(
                    -limit,
                    min(
                        limit,
                        x + (y - x) * weight
                    )
                )
                for x, y in zip(a, b)
            )

        return rotations

    @classmethod
    def evaluate(
        cls,
        engine,
        outgoing_dialogue,
        incoming_dialogue,
        outgoing_time,
        incoming_time,
        elapsed,
        transition_duration=0.30,
        outgoing_settings=None,
        incoming_settings=None
    ):

        if not all(
            math.isfinite(v)
            for v in (
                outgoing_time,
                incoming_time,
                elapsed,
                transition_duration
            )
        ):

            raise ValueError(
                "Invalid transition timing"
            )

        if (
            min(
                outgoing_time,
                incoming_time,
                elapsed
            ) < 0
            or transition_duration <= 0
        ):

            raise ValueError(
                "Invalid transition duration"
            )

        outgoing = engine.evaluate(
            outgoing_dialogue,
            outgoing_time,
            **(outgoing_settings or {})
        )

        incoming = engine.evaluate(
            incoming_dialogue,
            incoming_time,
            **(incoming_settings or {})
        )

        limits = {
            controller.name:
                engine.library.LIMITS[
                    key.split("_", 1)[1]
                ]
            for key, controller in
                engine.controller_map.items()
        }

        progress = max(
            0.0,
            min(
                1.0,
                elapsed / transition_duration
            )
        )

        rotations = cls.blend(
            outgoing["rotations"],
            incoming["rotations"],
            progress,
            limits
        )

        return {
            "outgoing_context":
                outgoing["context"],

            "incoming_context":
                incoming["context"],

            "progress": progress,

            "weight":
                cls.weight(progress),

            "rotations": rotations,

            "transition_duration":
                transition_duration,

            "completed":
                progress >= 1.0
        }

    @classmethod
    def apply(cls, engine, *args, **kwargs):

        import bpy

        result = cls.evaluate(
            engine,
            *args,
            **kwargs
        )

        for controller in engine.controls:

            controller.rotation_euler = (
                result["rotations"][
                    controller.name
                ]
            )

        bpy.context.view_layer.update()

        return result

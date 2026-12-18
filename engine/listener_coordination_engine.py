import math

from listener_head_animation_engine import (
    ListenerHeadAnimationEngine
)

from universal_facial_engine import (
    NEUTRAL,
    EMOTIONS,
    apply_expression,
    blink_at
)


class ListenerCoordinationEngine:

    TORSO_LIMITS = (4.0, 3.0, 3.0)

    BODY_REACTIONS = {
        "listen_neutral": (2.0, 0.0, 0.0),
        "listen_happy": (3.0, 0.0, 1.0),
        "listen_confused": (1.0, -2.0, 1.0),
        "listen_defensive": (-3.0, 0.0, 2.0),
        "listen_surprised": (-4.0, 0.0, 0.0),
        "listen_sad": (3.0, 1.0, 0.0)
    }

    def __init__(self, profile):

        self.profile = profile

        self.head = ListenerHeadAnimationEngine(
            profile
        )

    def evaluate(self, reaction):

        active = (
            reaction["active"]
            and reaction["role"] == "listener"
        )

        head = self.head.evaluate(reaction)

        facial_strength = (
            reaction["effective_facial_strength"]
            if active else 0.0
        )

        gesture_strength = (
            reaction["effective_gesture_strength"]
            if active else 0.0
        )

        emotion = reaction["facial_emotion"]

        target = EMOTIONS.get(emotion, NEUTRAL)

        facial_config = tuple(
            base + (value - base) * facial_strength
            for base, value in zip(NEUTRAL, target)
        )

        body_target = self.BODY_REACTIONS.get(
            reaction["head_motion"],
            (0.0, 0.0, 0.0)
        )

        torso_degrees = tuple(
            max(-limit, min(limit, value * gesture_strength))
            for value, limit in zip(
                body_target,
                self.TORSO_LIMITS
            )
        )

        return {
            "active": active,
            "role": reaction["role"],
            "reaction": reaction["reaction"],
            "weight": reaction["weight"],
            "head_rotation": head["rotation_radians"],
            "facial_config": facial_config,
            "facial_strength": facial_strength,
            "gesture_strength": gesture_strength,
            "torso_degrees": torso_degrees,
            "torso_rotation": tuple(
                math.radians(v)
                for v in torso_degrees
            )
        }

    def apply(
        self,
        rig,
        face,
        reaction,
        time,
        base_head,
        base_torso
    ):

        result = self.evaluate(reaction)

        # Leave speaker and idle animation untouched.

        if reaction["role"] != "listener":
            return result

        rig["head"].rotation_euler = tuple(
            base + offset
            for base, offset in zip(
                base_head,
                result["head_rotation"]
            )
        )

        rig["torso"].rotation_euler = tuple(
            base + offset
            for base, offset in zip(
                base_torso,
                result["torso_rotation"]
            )
        )

        blink = (
            blink_at(time)
            if self.profile.enabled("blinking")
            else 1.0
        )

        apply_expression(
            face,
            result["facial_config"],
            blink
        )

        return result

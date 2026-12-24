from production_movement_scheduler import (
    ProductionMovementScheduler
)

from walking_transition_engine import (
    WalkingTransitionEngine
)


class ProductionMovementCoordinator:

    def __init__(
        self,
        actors,
        manifest,
        instructions=None
    ):

        self.actors = list(actors)

        self.scheduler = ProductionMovementScheduler(
            self.actors,
            manifest,
            instructions
        )

        self.moving_ids = {
            actor["actor_id"]
            for actor in self.scheduler.moving_actors()
        }

        self.stationary_ids = {
            actor["actor_id"]
            for actor in self.scheduler.stationary_actors()
        }

        if self.moving_ids & self.stationary_ids:
            raise RuntimeError("Actor isolation failed")

        if len(
            self.moving_ids | self.stationary_ids
        ) != len(self.actors):

            raise RuntimeError("Incomplete actor assignment")

        self.transitions = {}

        for aid, schedule in self.scheduler.schedules.items():

            for segment in schedule:

                if segment["mode"] == "walk":

                    key = (aid, segment["index"])

                    self.transitions[key] = (
                        WalkingTransitionEngine(
                            segment["duration"]
                        )
                    )

    def moving_actors(self):

        return self.scheduler.moving_actors()

    def walking_actors(self):

        return self.moving_actors()

    def stationary_actors(self):

        return self.scheduler.stationary_actors()

    def engine_instructions(self, actor_id):

        return self.scheduler.engine_instructions(
            actor_id
        )

    def evaluate(
        self,
        actor_id,
        frame,
        speaking=False,
        gesture_active=False
    ):

        state = self.scheduler.evaluate(
            actor_id,
            frame
        )

        mode = state["mode"]

        use_movement = actor_id in self.moving_ids

        protected_dialogue = (
            speaking or gesture_active
        )

        result = {
            **state,
            "use_locomotion": use_movement,
            "use_stationary_foot_lock": not use_movement,
            "preserve_dialogue_gestures": True,
            "preserve_facial_animation": True,
            "speaking": bool(speaking),
            "gesture_active": bool(gesture_active),
            "arm_weight": 0.0,
            "head_weight": 0.0,
            "torso_weight": 0.0,
            "pelvis_weight": 0.0,
            "gait_time": 0.0,
            "turn_time": 0.0,
            "standing": mode == "stand"
        }

        if mode == "walk":

            key = (
                actor_id,
                state["index"]
            )

            transition = self.transitions[key].evaluate(
                state["elapsed"]
            )

            result.update(transition)

            result["arm_weight"] = (
                0.0 if protected_dialogue
                else transition["arm_weight"]
            )

            result["torso_weight"] = (
                0.0 if protected_dialogue
                else transition["motion_weight"]
            )

        elif mode == "turn":

            progress = state["progress"]

            weight = (
                16.0
                * progress ** 2
                * (1.0 - progress) ** 2
            )

            result["turn_time"] = state["elapsed"]

            result["pelvis_weight"] = weight

            result["head_weight"] = (
                0.0 if protected_dialogue
                else weight
            )

            result["torso_weight"] = (
                0.0 if protected_dialogue
                else weight
            )

            result["standing"] = (
                progress == 0.0
                or progress == 1.0
            )

        result["requires_standing_targets"] = (
            result["standing"]
        )

        return result

    def statistics(self):

        return {
            **self.scheduler.statistics(),
            "actor_isolation": True,
            "walking_transition_support": True,
            "turning_coordination": True,
            "dialogue_overlay_guard": True,
            "facial_animation_protection_requested": True,
            "legacy_walking_instructions": True
        }

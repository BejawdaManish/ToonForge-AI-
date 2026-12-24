import math

from locomotion_instruction_engine import (
    LocomotionInstructionEngine
)

from walking_transition_engine import (
    WalkingTransitionEngine
)


class ProductionLocomotionCoordinator:

    def __init__(
        self,
        actors,
        manifest,
        instructions=None
    ):

        self.actors = list(actors)

        self.manifest = manifest

        self.fps = float(manifest["fps"])

        self.scheduler = LocomotionInstructionEngine(
            self.actors,
            manifest,
            instructions
        )

        self.transitions = {}

        for aid, instruction in (
            self.scheduler.instructions.items()
        ):

            self.transitions[aid] = (
                WalkingTransitionEngine(
                    instruction["duration"],
                    transition_duration=1.0
                )
            )

        self.walking_ids = {
            actor["actor_id"]
            for actor in self.scheduler.walking_actors()
        }

        self.stationary_ids = {
            actor["actor_id"]
            for actor in self.scheduler.stationary_actors()
        }

        if self.walking_ids & self.stationary_ids:

            raise RuntimeError(
                "Locomotion actor isolation failed"
            )

        if len(
            self.walking_ids | self.stationary_ids
        ) != len(self.actors):

            raise RuntimeError(
                "Incomplete actor assignment"
            )

    def walking_actors(self):

        return self.scheduler.walking_actors()

    def stationary_actors(self):

        return self.scheduler.stationary_actors()

    def evaluate(
        self,
        actor_id,
        frame,
        speaking=False,
        gesture_active=False
    ):

        instruction = self.scheduler.evaluate(
            actor_id,
            frame
        )

        if actor_id not in self.walking_ids:

            return {
                "actor_id": actor_id,
                "state": "stationary",
                "gait_time": 0.0,
                "speed_weight": 0.0,
                "pelvis_weight": 0.0,
                "arm_weight": 0.0,
                "use_stationary_foot_lock": True,
                "use_locomotion": False
            }

        transition = self.transitions[
            actor_id
        ].evaluate(
            instruction["elapsed"]
        )

        # Preserve dialogue gestures and speaking
        # animation by disabling the arm overlay.

        arm_weight = transition["arm_weight"]

        if speaking or gesture_active:

            arm_weight = 0.0

        return {
            **instruction,
            **transition,
            "arm_weight": arm_weight,
            "preserve_dialogue_gestures": True,
            "use_stationary_foot_lock": False,
            "use_locomotion": True,
            "requires_standing_targets":
                transition["standing"]
        }

    def statistics(self):

        return {
            "actors": len(self.actors),
            "walking_actors": len(self.walking_ids),
            "stationary_actors": len(self.stationary_ids),
            "actor_isolation": True,
            "smooth_speed_transitions": True,
            "dialogue_arm_overlay_guard": True,
            "opt_in_locomotion": True
        }

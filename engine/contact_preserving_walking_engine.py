import math

from mathutils import Vector

from heading_aware_walking_engine import HeadingAwareWalkingEngine
from walking_transition_engine import WalkingTransitionEngine


class ContactPreservingWalkingEngine(HeadingAwareWalkingEngine):

    def __init__(
        self,
        actor,
        duration=4.0,
        speed_factor=0.75,
        ground_height=None
    ):

        super().__init__(
            actor,
            speed_factor=speed_factor,
            ground_height=ground_height
        )

        self.transition = WalkingTransitionEngine(duration)
        self.duration = duration

        initial = self.stride.evaluate(0.0)

        self.step_length = initial["step_length"]
        self.lift_height = initial["lift_height"]

        effective_time = (
            duration - self.transition.transition_duration
        )

        self.distance = (
            initial["speed"] * effective_time
        )

        self.step_count = max(
            2,
            math.ceil(self.distance / self.step_length) + 1
        )

        self.forward = self.heading_rotation @ Vector(
            (0.0, -1.0, 0.0)
        )

        self.flat_targets = {}

        for side in self.SIDES:

            target = self.ankle_rest[side].copy()

            lowest = min(
                (target @ point).z
                for point in self.sole_points[side]
            )

            target.translation.z += (
                self.ground_height - lowest
            )

            self.flat_targets[side] = target

        self.placements = []

        positions = {
            side: 0.0
            for side in self.SIDES
        }

        for index in range(self.step_count):

            side = self.SIDES[index % 2]

            destination = min(
                self.distance,
                self.distance * (index + 1)
                / (self.step_count - 1)
            )

            self.placements.append({
                "side": side,
                "start": positions[side],
                "end": destination
            })

            positions[side] = destination

    def evaluate(self, elapsed):

        transition = self.transition.evaluate(elapsed)

        gait_time = transition["gait_time"]

        effective_time = (
            self.duration
            - self.transition.transition_duration
        )

        progress = min(
            1.0,
            gait_time / effective_time
        )

        phase = progress * self.step_count

        index = min(
            self.step_count - 1,
            int(phase)
        )

        local = phase - index

        travel = WalkingTransitionEngine.smooth(local)

        positions = {
            side: 0.0
            for side in self.SIDES
        }

        lifts = {
            side: 0.0
            for side in self.SIDES
        }

        for placement in self.placements[:index]:

            positions[placement["side"]] = (
                placement["end"]
            )

        active = self.placements[index]

        side = active["side"]

        positions[side] = (
            active["start"]
            + (active["end"] - active["start"])
            * travel
        )

        lifts[side] = (
            self.lift_height
            * math.sin(math.pi * local) ** 2
        )

        if progress >= 1.0:

            positions = {
                side: self.distance
                for side in self.SIDES
            }

            lifts = {
                side: 0.0
                for side in self.SIDES
            }

        data = super().evaluate(gait_time)

        weight = transition["motion_weight"]

        data["root_offset"] = (
            self.forward * self.distance * progress
        )

        targets = {}

        for side in self.SIDES:

            target = self.flat_targets[side].copy()

            target.translation += (
                self.forward * positions[side]
            )

            target.translation.z += lifts[side]

            targets[side] = target

            foot = data["walking"]["feet"][side]

            foot["lift_height"] = lifts[side]

            foot["position"] = (
                foot["position"][0],
                -positions[side],
                lifts[side]
            )

            foot["planted"] = lifts[side] <= 1e-10

        data["targets"] = targets

        body = data["body"]

        body["translation"] = tuple(
            value * weight
            for value in body["translation"]
        )

        body["rotation"] = tuple(
            value * weight
            for value in body["rotation"]
        )

        # Synchronize arm movement with the actual
        # contact-preserving foot placement cycle.
        arm_phase = (phase / 2.0) % 1.0

        arm_input = {
            "feet": {
                "Left": {
                    "phase": arm_phase
                }
            }
        }

        arms = self.arm_swing.evaluate(
            arm_input,
            intensity=weight
        )

        data["arms"] = arms

        data["arm_coordination"] = {
            "physical_step_index": index,
            "physical_step_progress": local,
            "swinging_foot": active["side"],
            "arm_phase": arm_phase,
            "movement_weight": weight,
            "contact_synchronized": True
        }

        data["transition"] = transition

        data["contact_preserving"] = True

        return data

    def statistics(self):

        return {
            **super().statistics(),
            "duration": self.duration,
            "distance": self.distance,
            "step_count": self.step_count,
            "fixed_support_targets": True,
            "neutral_endpoint_targets": True
        }

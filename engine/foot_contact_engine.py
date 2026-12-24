import bpy
import math

from mathutils import Vector


class FootContactEngine:

    CONTACT_TOLERANCE = 0.015
    PENETRATION_TOLERANCE = 0.002
    RELEASE_TOLERANCE = 0.025

    def __init__(self, actor, ground_engine):

        self.actor = actor
        self.ground_engine = ground_engine

        self.soles = {
            side: actor["objects"][
                f"{side}_Advanced_Sole"
            ]
            for side in ("Left", "Right")
        }

        self.reset()

    def reset(self):

        self.previous_contacts = {
            "Left": False,
            "Right": False
        }

    def evaluate_foot(self, side):

        if side not in self.soles:
            raise ValueError("Invalid foot side")

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = (
            self.soles[side].evaluated_get(depsgraph)
        )

        points = [
            evaluated.matrix_world @ vertex.co
            for vertex in evaluated.data.vertices
        ]

        if not points:
            raise RuntimeError("Empty sole geometry")

        samples = []

        for point in points:

            result = self.ground_engine.detect(point)

            if result["detected"]:

                samples.append({
                    "position": tuple(point),
                    "clearance": result["clearance"],
                    "ground_height": result["ground_height"],
                    "normal": result["normal"]
                })

        previous = self.previous_contacts[side]

        if not samples:

            self.previous_contacts[side] = False

            return {
                "side": side,
                "state": "unsupported",
                "contact": False,
                "contact_started": False,
                "contact_ended": previous,
                "clearance": None,
                "penetration": None,
                "contact_center": None,
                "sample_count": 0
            }

        clearance = min(
            item["clearance"]
            for item in samples
        )

        penetration = max(
            0.0, -clearance
        )

        tolerance = (
            self.RELEASE_TOLERANCE
            if previous
            else self.CONTACT_TOLERANCE
        )

        contact = (
            -self.PENETRATION_TOLERANCE
            <= clearance
            <= tolerance
        )

        if penetration > self.PENETRATION_TOLERANCE:

            state = "penetrating"

        elif contact:

            state = "grounded"

        else:

            state = "airborne"

        contact_points = [
            item
            for item in samples
            if (
                -self.PENETRATION_TOLERANCE
                <= item["clearance"]
                <= tolerance
            )
        ]

        center = None

        if contact and contact_points:

            center = tuple(
                sum(
                    item["position"][axis]
                    for item in contact_points
                ) / len(contact_points)
                for axis in range(3)
            )

        self.previous_contacts[side] = contact

        return {
            "side": side,
            "state": state,
            "contact": contact,
            "contact_started": contact and not previous,
            "contact_ended": previous and not contact,
            "clearance": clearance,
            "penetration": penetration,
            "contact_center": center,
            "sample_count": len(samples),
            "contact_samples": len(contact_points)
        }

    def evaluate(self):

        bpy.context.view_layer.update()

        feet = {
            side: self.evaluate_foot(side)
            for side in ("Left", "Right")
        }

        contacts = [
            side
            for side, result in feet.items()
            if result["contact"]
        ]

        penetrating = [
            side
            for side, result in feet.items()
            if result["state"] == "penetrating"
        ]

        return {
            "feet": feet,
            "contact_feet": contacts,
            "contact_count": len(contacts),
            "penetrating_feet": penetrating,
            "double_contact": len(contacts) == 2,
            "single_contact": len(contacts) == 1,
            "no_contact": len(contacts) == 0
        }

    def statistics(self):

        return {
            "world_space_contact": True,
            "evaluated_sole_geometry": True,
            "absolute_ground_reference": True,
            "contact_hysteresis": True,
            "contact_transition_detection": True,
            "penetration_detection": True,
            "independent_foot_detection": True,
            "automatic_foot_locking": False
        }

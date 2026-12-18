
from mathutils import Vector


class GazeTargetEngine:

    def __init__(self, actors, timeline):

        self.actors = {
            actor["actor_id"]: actor
            for actor in actors
        }

        self.timeline = sorted(
            timeline,
            key=lambda line: line["start"]
        )

        self.ids = list(self.actors)

        if len(self.ids) < 2:
            raise ValueError(
                "At least two actors required"
            )

        for line in self.timeline:

            if line["speaker"] not in self.actors:
                raise ValueError("Unknown speaker")

    def eye_center(self, actor_id):

        actor = self.actors[actor_id]

        positions = [
            actor["face"]["eyes"][side]
            ["controller"].matrix_world.translation
            for side in ("Left", "Right")
        ]

        return (positions[0] + positions[1]) / 2

    def forward_target(self, actor_id):

        actor = self.actors[actor_id]

        orientation = (
            actor["rig"]["head"]
            .matrix_world.to_quaternion()
        )

        return (
            self.eye_center(actor_id)
            + orientation @ Vector((0, -5, 0))
        )

    def evaluate(self, actor_id, time):

        active = next(
            (
                line for line in self.timeline
                if line["start"] <= time < line["end"]
            ),
            None
        )

        if active is None:

            return {
                "role": "idle",
                "emotion": "neutral",
                "target_id": None,
                "target": self.forward_target(actor_id)
            }

        speaker = active["speaker"]

        if actor_id != speaker:

            target_id = speaker
            role = "listener"

        else:

            role = "speaker"

            others = [
                name for name in self.ids
                if name != actor_id
            ]

            origin = self.eye_center(actor_id)

            target_id = min(
                others,
                key=lambda name: (
                    self.eye_center(name) - origin
                ).length
            )

        return {
            "role": role,
            "emotion": active.get(
                "emotion", "neutral"
            ),
            "target_id": target_id,
            "target": self.eye_center(target_id)
        }


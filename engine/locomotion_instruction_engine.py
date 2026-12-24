import math


class LocomotionInstructionEngine:

    def __init__(self, actors, manifest, instructions=None):

        self.total_frames = int(manifest["total_frames"])
        self.fps = float(manifest["fps"])

        if (
            self.total_frames <= 0
            or not math.isfinite(self.fps)
            or self.fps <= 0
        ):
            raise ValueError("Invalid production timing")

        self.actors = {
            actor["actor_id"]: actor
            for actor in actors
        }

        self.instructions = {}

        if instructions is None:
            instructions = []

        for instruction in instructions:

            aid = instruction["actor_id"]

            if aid not in self.actors:
                raise ValueError(f"Unknown actor: {aid}")

            if not self.actors[aid].get("full_body_assembled"):
                raise ValueError(
                    f"Advanced body required: {aid}"
                )

            start = instruction["start_frame"]
            end = instruction["end_frame"]

            if type(start) is not int or type(end) is not int:
                raise ValueError("Frame numbers must be integers")

            speed = float(
                instruction.get("speed_factor", 0.75)
            )

            if not 1 <= start < end <= self.total_frames:
                raise ValueError("Invalid locomotion frame range")

            if not math.isfinite(speed) or not 0.5 <= speed <= 1.5:
                raise ValueError("Invalid walking speed")

            if aid in self.instructions:
                raise ValueError(
                    f"Only one walking segment supported: {aid}"
                )

            duration = (end - start) / self.fps

            if duration < 2.0:
                raise ValueError(
                    "Walking segment must be at least two seconds"
                )

            self.instructions[aid] = {
                "actor_id": aid,
                "start_frame": start,
                "end_frame": end,
                "speed_factor": speed,
                "duration": duration,
                "direction": (0.0, -1.0, 0.0)
            }

    def walking_actors(self):

        return [
            actor for aid, actor in self.actors.items()
            if aid in self.instructions
        ]

    def stationary_actors(self):

        return [
            actor for aid, actor in self.actors.items()
            if aid not in self.instructions
        ]

    def evaluate(self, actor_id, frame):

        if actor_id not in self.actors:
            raise ValueError("Unknown actor")

        if type(frame) is not int:
            raise ValueError("Frame must be an integer")

        if not 1 <= frame <= self.total_frames:
            raise ValueError("Invalid frame")

        instruction = self.instructions.get(actor_id)

        if instruction is None:

            return {
                "actor_id": actor_id,
                "state": "standing",
                "walking": False,
                "elapsed": 0.0
            }

        start = instruction["start_frame"]
        end = instruction["end_frame"]

        if frame < start:

            state = "standing_before"
            elapsed = 0.0

        elif frame <= end:

            state = "walking"
            elapsed = (frame - start) / self.fps

        else:

            state = "standing_after"
            elapsed = instruction["duration"]

        return {
            **instruction,
            "state": state,
            "walking": state == "walking",
            "elapsed": elapsed
        }

    def statistics(self):

        return {
            "actors": len(self.actors),
            "walking_actors": len(self.instructions),
            "stationary_actors":
                len(self.actors) - len(self.instructions),
            "instructions": len(self.instructions),
            "frames": self.total_frames,
            "fps": self.fps,
            "opt_in_locomotion": True
        }

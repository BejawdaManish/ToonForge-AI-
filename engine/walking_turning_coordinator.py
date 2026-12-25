import math


class WalkingTurningCoordinator:

    def __init__(
        self,
        instructions,
        initial_heading=0.0
    ):

        if not math.isfinite(initial_heading):
            raise ValueError("Invalid initial heading")

        self.initial_heading = initial_heading
        self.segments = []

        cursor = 0.0
        heading = initial_heading

        for index, instruction in enumerate(instructions):

            mode = instruction["mode"]

            duration = float(
                instruction["duration"]
            )

            if not math.isfinite(duration) or duration <= 0:
                raise ValueError("Invalid duration")

            segment = {
                "index": index,
                "mode": mode,
                "start": cursor,
                "end": cursor + duration,
                "duration": duration,
                "start_heading": heading,
                "end_heading": heading
            }

            if mode in ("walk", "turn"):

                personality_movement = instruction.get(
                    "personality_movement", False
                )

                if type(personality_movement) is not bool:
                    raise ValueError(
                        "Invalid personality movement flag"
                    )

                segment["personality_movement"] = (
                    personality_movement
                )

            if mode == "walk":

                speed = float(
                    instruction.get("speed_factor", 0.75)
                )

                if not math.isfinite(speed) or not 0.5 <= speed <= 1.5:
                    raise ValueError("Invalid walking speed")

                if duration < 2.0:
                    raise ValueError("Walking duration too short")

                segment["speed_factor"] = speed

            elif mode == "turn":

                angle = float(instruction["angle"])

                if not math.isfinite(angle) or not 0 < abs(angle) <= 180:
                    raise ValueError("Invalid turning angle")

                if duration < 2.0:
                    raise ValueError("Turning duration too short")

                segment["angle"] = angle

                heading += angle

                segment["end_heading"] = heading

            elif mode != "stand":

                raise ValueError(
                    f"Unsupported movement mode: {mode}"
                )

            self.segments.append(segment)

            cursor += duration

        if not self.segments:
            raise ValueError("Empty movement sequence")

        self.duration = cursor
        self.final_heading = heading

    def evaluate(self, elapsed):

        if not math.isfinite(elapsed):
            raise ValueError("Invalid elapsed time")

        t = max(
            0.0,
            min(self.duration, elapsed)
        )

        for segment in self.segments:

            if segment["start"] <= t < segment["end"]:

                local_time = t - segment["start"]

                return {
                    **segment,
                    "elapsed": t,
                    "local_time": local_time,
                    "progress":
                        local_time / segment["duration"],
                    "completed": False
                }

        return {
            "mode": "stand",
            "index": len(self.segments),
            "elapsed": t,
            "local_time": 0.0,
            "progress": 1.0,
            "start_heading": self.final_heading,
            "end_heading": self.final_heading,
            "completed": True
        }

    def statistics(self):

        return {
            "segments": len(self.segments),
            "walking_segments": sum(
                s["mode"] == "walk"
                for s in self.segments
            ),
            "turning_segments": sum(
                s["mode"] == "turn"
                for s in self.segments
            ),
            "standing_segments": sum(
                s["mode"] == "stand"
                for s in self.segments
            ),
            "duration": self.duration,
            "initial_heading": self.initial_heading,
            "final_heading": self.final_heading,
            "sequential_execution": True,
            "heading_continuity": True
        }

import math

from emotional_animation_config import EmotionalAnimationConfig

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)


class ProductionMovementScheduler:

    MODES = ("stand", "walk", "turn")

    def __init__(self, actors, manifest, instructions=None):

        self.total_frames = int(manifest["total_frames"])
        self.fps = float(manifest["fps"])

        if (
            self.total_frames < 2
            or not math.isfinite(self.fps)
            or self.fps <= 0
        ):
            raise ValueError("Invalid production timing")

        actors = list(actors)

        self.actors = {
            actor["actor_id"]: actor
            for actor in actors
        }

        if len(self.actors) != len(actors):
            raise ValueError("Duplicate actor IDs")

        self.instructions = {}

        emotional_config = EmotionalAnimationConfig()

        for instruction in instructions or []:

            aid = instruction["actor_id"]

            if aid not in self.actors:
                raise ValueError(f"Unknown actor: {aid}")

            if not self.actors[aid].get("full_body_assembled"):
                raise ValueError(
                    f"Advanced body required: {aid}"
                )

            mode = instruction.get("mode", "walk")

            if mode not in self.MODES:
                raise ValueError(f"Invalid movement mode: {mode}")

            start = instruction["start_frame"]
            end = instruction["end_frame"]

            if type(start) is not int or type(end) is not int:
                raise ValueError("Frame numbers must be integers")

            if not 1 <= start < end <= self.total_frames:
                raise ValueError("Invalid movement frame range")

            duration = (end - start) / self.fps

            segment = {
                "actor_id": aid,
                "mode": mode,
                "start_frame": start,
                "end_frame": end,
                "duration": duration
            }

            if mode in ("walk", "turn") and duration < 2.0:
                raise ValueError(
                    "Movement must be at least two seconds"
                )

            emotion_movement = instruction.get(
                "emotion_movement", False
            )

            if mode in ("walk", "turn"):

                feature = (
                    "walking" if mode == "walk"
                    else "turning"
                )

                emotion_movement = (
                    emotional_config.resolve_movement(
                        feature, instruction
                    )
                )

            if type(emotion_movement) is not bool:
                raise ValueError(
                    "Invalid emotion movement flag"
                )

            if emotion_movement and mode not in ("walk", "turn"):
                raise ValueError(
                    "Emotion movement supports walking and turning only"
                )

            if mode == "walk":

                segment["emotion_movement"] = emotion_movement

                speed = float(
                    instruction.get("speed_factor", 0.75)
                )

                if not math.isfinite(speed) or not 0.5 <= speed <= 1.5:
                    raise ValueError("Invalid walking speed")

                personality_movement = instruction.get(
                    "personality_movement", False
                )

                if type(personality_movement) is not bool:
                    raise ValueError(
                        "Invalid personality movement flag"
                    )

                segment["base_speed_factor"] = speed
                segment["personality_movement"] = personality_movement

                if personality_movement:

                    profile = PersonalityMovementProfile.from_character(
                        self.actors[aid]["character_id"]
                    )

                    segment["personality"] = profile.profile.type

                    speed = profile.walking_speed(speed)

                segment["speed_factor"] = speed

            elif mode == "turn":

                angle = float(instruction["angle"])

                if (
                    not math.isfinite(angle)
                    or not 0 < abs(angle) <= 180
                ):
                    raise ValueError("Invalid turning angle")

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

                if personality_movement:

                    profile = PersonalityMovementProfile.from_character(
                        self.actors[aid]["character_id"]
                    )

                    segment["personality"] = profile.profile.type

                segment["angle"] = angle
                segment["emotion_movement"] = emotion_movement

            self.instructions.setdefault(
                aid, []
            ).append(segment)

        self.schedules = {}

        for aid, segments in self.instructions.items():

            segments.sort(
                key=lambda item: item["start_frame"]
            )

            cursor = 1
            schedule = []

            for segment in segments:

                start = segment["start_frame"]

                if start < cursor:
                    raise ValueError(
                        f"Overlapping movement segments: {aid}"
                    )

                if start > cursor:

                    schedule.append(
                        self.standing_segment(
                            aid, cursor, start
                        )
                    )

                schedule.append(segment.copy())

                cursor = segment["end_frame"]

            if cursor < self.total_frames:

                schedule.append(
                    self.standing_segment(
                        aid,
                        cursor,
                        self.total_frames
                    )
                )

            for index, segment in enumerate(schedule):
                segment["index"] = index

            self.schedules[aid] = schedule

    def standing_segment(self, aid, start, end):

        return {
            "actor_id": aid,
            "mode": "stand",
            "start_frame": start,
            "end_frame": end,
            "duration": (end - start) / self.fps
        }

    def moving_actors(self):

        return [
            actor
            for aid, actor in self.actors.items()
            if any(
                segment["mode"] in ("walk", "turn")
                for segment in self.schedules.get(aid, [])
            )
        ]

    def stationary_actors(self):

        moving_ids = {
            actor["actor_id"]
            for actor in self.moving_actors()
        }

        return [
            actor
            for aid, actor in self.actors.items()
            if aid not in moving_ids
        ]

    def evaluate(self, actor_id, frame):

        if actor_id not in self.actors:
            raise ValueError("Unknown actor")

        if type(frame) is not int:
            raise ValueError("Frame must be an integer")

        if not 1 <= frame <= self.total_frames:
            raise ValueError("Invalid frame")

        schedule = self.schedules.get(actor_id)

        if not schedule:

            return {
                "actor_id": actor_id,
                "mode": "stand",
                "state": "stationary",
                "elapsed": 0.0,
                "progress": 0.0,
                "moving": False
            }

        for segment in schedule:

            start = segment["start_frame"]
            end = segment["end_frame"]

            if start <= frame < end or (
                frame == self.total_frames
                and frame == end
            ):

                elapsed = (frame - start) / self.fps

                completed = frame == end

                return {
                    **segment,
                    "state": segment["mode"],
                    "elapsed": elapsed,
                    "progress": elapsed / segment["duration"],
                    "moving": (
                        segment["mode"] != "stand"
                        and not completed
                    ),
                    "completed": completed
                }

        raise RuntimeError("Movement schedule gap")

    def engine_instructions(self, actor_id):

        if actor_id not in self.actors:
            raise ValueError("Unknown actor")

        schedule = self.schedules.get(actor_id)

        if not schedule:
            return []

        result = []

        for segment in schedule:

            instruction = {
                "mode": segment["mode"],
                "duration": segment["duration"]
            }

            if segment["mode"] == "walk":

                instruction["speed_factor"] = (
                    segment["speed_factor"]
                )

            elif segment["mode"] == "turn":

                instruction["angle"] = segment["angle"]

                if segment.get("personality_movement", False):

                    instruction["personality_movement"] = True

            if segment["mode"] in ("walk", "turn"):
                instruction["emotion_movement"] = (
                    segment.get("emotion_movement", False)
                )

            result.append(instruction)

        return result

    def statistics(self):

        segments = [
            segment
            for schedule in self.schedules.values()
            for segment in schedule
        ]

        return {
            "actors": len(self.actors),
            "moving_actors": len(self.moving_actors()),
            "stationary_actors": len(self.stationary_actors()),
            "scheduled_segments": len(segments),
            "walking_segments": sum(
                s["mode"] == "walk" for s in segments
            ),
            "turning_segments": sum(
                s["mode"] == "turn" for s in segments
            ),
            "standing_segments": sum(
                s["mode"] == "stand" for s in segments
            ),
            "frames": self.total_frames,
            "fps": self.fps,
            "multi_segment_movement": True,
            "automatic_standing": True,
            "overlap_validation": True
        }

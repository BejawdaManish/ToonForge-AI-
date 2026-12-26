import math
from copy import deepcopy

from unified_emotion_movement_engine import (
    UnifiedEmotionMovementEngine
)


class EmotionMovementFrameCache:

    def __init__(
        self,
        actors,
        timeline,
        manifest,
        transition_duration=0.4
    ):

        actors = list(actors)

        self.total_frames = manifest["total_frames"]
        self.fps = float(manifest["fps"])

        if (
            type(self.total_frames) is not int
            or self.total_frames < 1
            or not math.isfinite(self.fps)
            or self.fps <= 0.0
        ):
            raise ValueError("Invalid frame timing")

        self.engine = UnifiedEmotionMovementEngine(
            actors,
            timeline,
            transition_duration
        )

        self.actor_ids = tuple(
            actor["actor_id"]
            for actor in actors
        )

        self.cache = {
            aid: {}
            for aid in self.actor_ids
        }

        self.build()

    def build(self):

        self.engine.reset()

        cache = {
            aid: {}
            for aid in self.actor_ids
        }

        for frame in range(
            1,
            self.total_frames + 1
        ):

            time = (frame - 1) / self.fps

            for aid in self.actor_ids:

                cache[aid][frame] = (
                    self.engine.evaluate(
                        aid,
                        time
                    )
                )

        self.cache = cache

    def evaluate(
        self,
        actor_id,
        frame,
        base_speed=0.75,
        personality_movement=True
    ):

        if actor_id not in self.cache:
            raise ValueError("Unknown actor")

        if (
            type(frame) is not int
            or not 1 <= frame <= self.total_frames
        ):
            raise ValueError("Invalid frame")

        if type(personality_movement) is not bool:
            raise ValueError("Invalid personality flag")

        if isinstance(base_speed, bool):
            raise ValueError("Invalid base speed")

        base_speed = float(base_speed)

        if (
            not math.isfinite(base_speed)
            or not 0.5 <= base_speed <= 1.5
        ):
            raise ValueError("Invalid base speed")

        result = deepcopy(
            self.cache[actor_id][frame]
        )

        profile = self.engine.profiles[actor_id]

        if personality_movement:

            baseline = profile.evaluate(
                "neutral",
                0.0,
                base_speed
            )

            speed = baseline["personality_walking_speed"]

            bias = baseline["personality_turning_bias"]

        else:

            speed = base_speed
            bias = 0.0

        result["base_speed_factor"] = base_speed

        result["personality_movement"] = (
            personality_movement
        )

        result["personality_walking_speed"] = speed

        result["personality_turning_bias"] = bias

        result["walking_speed_factor"] = profile.clamp(
            speed * result["emotion_walking_multiplier"],
            0.5,
            1.5
        )

        result["turning_bias"] = profile.clamp(
            bias + result["emotion_turning_bias"],
            -0.25,
            0.25
        )

        return result

    def statistics(self):

        return {
            "actors": len(self.actor_ids),
            "frames": self.total_frames,
            "fps": self.fps,
            "cached_actor_frames": sum(
                len(frames)
                for frames in self.cache.values()
            ),
            "deterministic_frame_access": True,
            "random_frame_access": True,
            "actor_isolation": True,
            "custom_base_speed": True,
            "personality_opt_out": True,
            "blender_independent": True
        }

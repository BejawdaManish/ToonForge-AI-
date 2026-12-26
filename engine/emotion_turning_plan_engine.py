from emotion_movement_frame_cache import EmotionMovementFrameCache

from emotional_turning_clock import EmotionalTurningClock

from emotional_turning_upper_body_engine import (
    EmotionalTurningUpperBodyEngine
)


class EmotionTurningPlanEngine:

    def __init__(self, frame_cache):

        if not isinstance(
            frame_cache,
            EmotionMovementFrameCache
        ):
            raise TypeError("Emotion frame cache required")

        self.frame_cache = frame_cache
        self.fps = frame_cache.fps

    def resolve(
        self,
        actor_id,
        start_frame,
        end_frame,
        personality_movement=False,
        emotion_movement=False
    ):

        if type(personality_movement) is not bool:
            raise ValueError("Invalid personality flag")

        if type(emotion_movement) is not bool:
            raise ValueError("Invalid emotion flag")

        if actor_id not in self.frame_cache.actor_ids:
            raise ValueError("Unknown actor")

        if (
            type(start_frame) is not int
            or type(end_frame) is not int
            or not 1 <= start_frame < end_frame
            <= self.frame_cache.total_frames
        ):
            raise ValueError("Invalid turning frame range")

        if not emotion_movement:
            return None

        duration = (
            end_frame - start_frame
        ) / self.fps

        frame_biases = {}
        frame_profiles = {}

        dynamic_frames = 0

        for frame in range(
            start_frame,
            end_frame + 1
        ):

            state = self.frame_cache.evaluate(
                actor_id,
                frame,
                personality_movement=personality_movement
            )

            frame_biases[frame] = state["turning_bias"]

            torso = state[
                "emotion_torso_motion_multiplier"
            ]

            head = state[
                "emotion_head_motion_multiplier"
            ]

            frame_profiles[frame] = {
                "torso_multiplier": torso,
                "head_multiplier": head
            }

            if (
                abs(state["emotion_turning_bias"]) > 1e-9
                or abs(torso - 1.0) > 1e-9
                or abs(head - 1.0) > 1e-9
            ):
                dynamic_frames += 1

        clock = EmotionalTurningClock(
            duration=duration,
            frame_biases=frame_biases,
            fps=self.fps
        )

        upper_body = EmotionalTurningUpperBodyEngine(
            duration=duration,
            frame_profiles=frame_profiles,
            fps=self.fps
        )

        return {
            "actor_id": actor_id,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "duration": duration,
            "fps": self.fps,
            "personality_movement": personality_movement,
            "emotion_movement": True,
            "frame_biases": frame_biases,
            "frame_profiles": frame_profiles,
            "clock": clock,
            "upper_body": upper_body,
            "dynamic_frames": dynamic_frames,
            "preserve_duration": True,
            "preserve_final_angle": True
        }

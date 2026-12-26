import math


class EmotionWalkingSpeedEngine:

    def __init__(self, frame_cache):

        self.cache = frame_cache

    def resolve(
        self,
        actor_id,
        start_frame,
        end_frame,
        base_speed=0.75,
        personality_movement=False,
        emotion_movement=False
    ):

        for flag in (
            personality_movement,
            emotion_movement
        ):

            if type(flag) is not bool:
                raise ValueError("Invalid movement flag")

        if (
            type(start_frame) is not int
            or type(end_frame) is not int
            or not 1 <= start_frame < end_frame
            <= self.cache.total_frames
        ):
            raise ValueError("Invalid walking frame range")

        initial = self.cache.evaluate(
            actor_id,
            start_frame,
            base_speed,
            personality_movement
        )

        baseline = initial["personality_walking_speed"]

        samples = {}

        for frame in range(
            start_frame,
            end_frame + 1
        ):

            result = self.cache.evaluate(
                actor_id,
                frame,
                base_speed,
                personality_movement
            )

            speed = (
                result["walking_speed_factor"]
                if emotion_movement
                else baseline
            )

            samples[frame] = speed

        values = list(samples.values())

        intervals = end_frame - start_frame

        if emotion_movement and min(values) == max(values):

            average = values[0]

        elif emotion_movement:

            average = math.fsum(
                (values[index] + values[index + 1]) / 2.0
                for index in range(intervals)
            ) / intervals

            average = max(
                0.5,
                min(1.5, average)
            )

        else:

            average = baseline

        return {
            "actor_id": actor_id,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "duration": intervals / self.cache.fps,

            "base_speed_factor": float(base_speed),
            "personality_movement": personality_movement,
            "emotion_movement": emotion_movement,

            "baseline_speed_factor": baseline,
            "resolved_speed_factor": average,

            "minimum_speed_factor": min(values),
            "maximum_speed_factor": max(values),

            "frame_speeds": samples,
            "frame_count": len(samples),

            "preserve_segment_duration": True,
            "fixed_segment_speed": True,
            "foot_placement_rebuild_required": False
        }

    def statistics(self):

        return {
            "emotion_aware_speed_resolution": True,
            "segment_average_speed": True,
            "trapezoidal_integration": True,
            "bounded_speed": True,
            "personality_opt_in": True,
            "emotion_opt_in": True,
            "blender_independent": True
        }

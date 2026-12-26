from natural_mouth_relaxation_engine import (
    NaturalMouthRelaxationEngine as Relaxation
)


class SpeechPauseProtectionEngine:

    PROFILE_VERSION = 1

    @classmethod
    def evaluate(
        cls,
        pose,
        cues,
        timeline,
        speaker,
        time,
        personality,
        emotion="neutral",
        enabled=True
    ):

        pose = tuple(pose)

        if not enabled:
            return pose

        rest = Relaxation.REST_POSE

        active = next(
            (
                line for line in timeline
                if line["speaker"] == speaker
                and line["start"] <= time < line["end"]
            ),
            None
        )

        # Listeners and idle characters must remain silent.
        if active is None:
            return rest

        cue = next(
            (
                item for item in cues
                if item["speaker"] == speaker
                and item["start"] <= time < item["end"]
            ),
            None
        )

        if cue is None:
            return rest

        if cue["value"] == "X":
            return rest

        if cue["value"] == "A" or pose[1] <= rest[1]:
            return pose

        # Relax only the final open cue of a dialogue.
        if abs(cue["end"] - active["end"]) > 0.001:
            return pose

        duration = min(
            Relaxation.relaxation_duration(
                personality,
                emotion,
                pause_duration=0.30
            ),
            (cue["end"] - cue["start"]) * 0.25
        )

        remaining = active["end"] - time

        if duration <= 0 or remaining >= duration:
            return pose

        return Relaxation.evaluate(
            pose,
            personality,
            emotion,
            elapsed=duration - remaining,
            pause_duration=duration * 2.0,
            speaking=False,
            listener=False
        )

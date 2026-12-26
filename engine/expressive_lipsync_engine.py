from expressive_mouth_engine import ExpressiveMouthEngine
from speaking_intensity_engine import SpeakingIntensityEngine


class ExpressiveLipSyncEngine:

    @classmethod
    def evaluate(
        cls,
        pose,
        personality,
        time,
        emotion="neutral",
        strength=1.0,
        speaking=True,
        phase_offset=0.0
    ):

        if not speaking or pose[1] <= 0.10:
            return tuple(pose)

        expressive = ExpressiveMouthEngine.evaluate(
            pose=pose,
            personality=personality,
            emotion=emotion,
            strength=strength
        )

        return SpeakingIntensityEngine.evaluate(
            pose=expressive,
            personality=personality,
            time=time,
            strength=strength,
            phase_offset=phase_offset
        )

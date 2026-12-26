from expressive_mouth_engine import ExpressiveMouthEngine
from speaking_intensity_engine import SpeakingIntensityEngine

from emotional_lipsync_config import EmotionalLipSyncConfig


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
        phase_offset=0.0,
        audio_intensity=None,
        emotional_lipsync=None
    ):

        if not speaking or pose[1] <= 0.10:
            return tuple(pose)

        if EmotionalLipSyncConfig.enabled(emotional_lipsync):

            from unified_emotional_lipsync_engine import (
                UnifiedEmotionalLipSyncEngine
            )

            result = UnifiedEmotionalLipSyncEngine.evaluate(
                pose=pose,
                personality=personality,
                emotion=emotion,
                intensity=(
                    audio_intensity
                    if audio_intensity is not None
                    else 0.5
                ),
                strength=strength,
                speaking=speaking,
                intensity_enabled=audio_intensity is not None,
                transition_enabled=False,
                coordination_enabled=True,
                relaxation_enabled=False
            )

            width, opening = result["mouth_pose"]

            # Simulate jaw activity using the existing
            # mouth opening controller.

            if opening > 0.10:

                jaw = result["jaw_activity"]
                facial = result["facial_coordination"]

                articulation = min(
                    1.0,
                    max(0.0, (opening - 0.10) / 0.35)
                )

                articulation = (
                    articulation * articulation
                    * (3.0 - 2.0 * articulation)
                )

                opening_gain = (
                    0.04 * jaw + 0.015 * facial
                ) * articulation

                opening = min(
                    max(1.65, opening),
                    opening * (1.0 + opening_gain)
                )

            return width, opening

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

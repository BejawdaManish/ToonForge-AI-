import math

from emotional_mouth_profile_engine import (
    EmotionalMouthProfileEngine
)

from audio_speech_intensity_engine import (
    AudioSpeechIntensityEngine
)

from adaptive_mouth_transition_engine import (
    AdaptiveMouthTransitionEngine
)

from emotional_jaw_coordination_engine import (
    EmotionalJawCoordinationEngine
)

from natural_mouth_relaxation_engine import (
    NaturalMouthRelaxationEngine
)


class UnifiedEmotionalLipSyncEngine:

    PROFILE_VERSION = 1

    @classmethod
    def evaluate(
        cls,
        pose,
        personality,
        emotion="neutral",
        intensity=0.5,
        strength=1.0,
        speaking=True,
        listener=False,
        next_pose=None,
        transition_progress=0.0,
        pause_elapsed=0.0,
        pause_duration=0.30,
        enabled=True,
        emotional_enabled=True,
        intensity_enabled=True,
        transition_enabled=True,
        coordination_enabled=True,
        relaxation_enabled=True
    ):

        if len(pose) != 2:
            raise ValueError("Invalid mouth pose")

        if not all(
            math.isfinite(v) and v > 0
            for v in pose
        ):
            raise ValueError("Invalid mouth dimensions")

        if not all(
            math.isfinite(v)
            for v in (
                intensity,
                strength,
                transition_progress,
                pause_elapsed,
                pause_duration
            )
        ):
            raise ValueError("Invalid profile input")

        if pause_elapsed < 0 or pause_duration < 0:
            raise ValueError("Invalid pause timing")

        if personality not in (
            EmotionalMouthProfileEngine.PERSONALITIES
        ):
            raise ValueError("Unknown personality")

        strength = max(0.0, min(1.0, strength))

        intensity = max(0.0, min(1.0, intensity))

        original = tuple(pose)

        result = {
            "profile_version": cls.PROFILE_VERSION,
            "original_pose": original,
            "mouth_pose": original,
            "jaw_activity": 0.0,
            "facial_coordination": 0.0,
            "intensity": intensity,
            "enabled": bool(enabled),
            "modified": False,
            "stages": []
        }

        if not enabled or strength == 0.0:
            return result

        current = original

        # Listener isolation has the highest priority.
        if listener:

            current = NaturalMouthRelaxationEngine.REST_POSE

            result["mouth_pose"] = current

            result["modified"] = current != original

            result["stages"].append("listener_isolation")

            return result

        # Relaxation is only permitted outside speech.
        if not speaking:

            if relaxation_enabled:

                current = (
                    NaturalMouthRelaxationEngine.evaluate(
                        original,
                        personality,
                        emotion,
                        elapsed=pause_elapsed,
                        pause_duration=pause_duration
                    )
                )

                result["stages"].append("relaxation")

            result["mouth_pose"] = current

            result["modified"] = current != original

            return result

        # Preserve active closed phonemes exactly.
        if original[1] <= 0.10:
            return result

        if (
            transition_enabled
            and next_pose is not None
            and transition_progress > 0.0
        ):

            current = (
                AdaptiveMouthTransitionEngine.evaluate(
                    current,
                    next_pose,
                    transition_progress
                )
            )

            result["stages"].append("transition")

        if emotional_enabled:

            current = EmotionalMouthProfileEngine.evaluate(
                current,
                personality,
                emotion,
                strength
            )

            result["stages"].append("emotion")

        if intensity_enabled:

            current = AudioSpeechIntensityEngine.evaluate(
                current,
                intensity,
                strength
            )

            result["stages"].append("audio_intensity")

        if coordination_enabled:

            coordination = (
                EmotionalJawCoordinationEngine.evaluate(
                    current,
                    personality,
                    emotion,
                    intensity,
                    strength
                )
            )

            result["jaw_activity"] = (
                coordination["jaw_activity"]
            )

            result["facial_coordination"] = (
                coordination["facial_coordination"]
            )

            result["stages"].append("coordination")

        result["mouth_pose"] = current

        result["modified"] = current != original

        return result

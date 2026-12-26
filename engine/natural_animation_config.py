import os

from emotional_animation_config import EmotionalAnimationConfig


class NaturalAnimationConfig:

    MASTER = "TOONFORGE_NATURAL_ANIMATION"

    FEATURES = (
        "TOONFORGE_ADVANCED_BODY",
        "TOONFORGE_EMOTIONAL_ANIMATION",
        "TOONFORGE_NATURAL_ARM_RELAXATION",
        "TOONFORGE_GEOMETRY_ARM_RELAXATION",
        "TOONFORGE_NATURAL_GESTURES",
        "TOONFORGE_NATURAL_HAND_POSTURE",
        "TOONFORGE_NATURAL_SHOULDERS",
        "TOONFORGE_DYNAMIC_STANDING",
        "TOONFORGE_NATURAL_REACTIONS",
        "TOONFORGE_FULL_BODY_COORDINATION",
        "TOONFORGE_NATURAL_SWING_FOOT",
        "TOONFORGE_NATURAL_WALKING_ARMS",
        "TOONFORGE_NATURAL_WALKING_PELVIS",
        "TOONFORGE_REFINED_SHOULDERS",
        "TOONFORGE_REFINED_TRANSITIONS",
        "TOONFORGE_NATURAL_FACIAL_EXPRESSIONS",
        "TOONFORGE_EMOTIONAL_EYEBROWS",
        "TOONFORGE_NATURAL_GAZE",
        "TOONFORGE_INTELLIGENT_BLINKING",
        "TOONFORGE_FACIAL_MICRO_EXPRESSIONS",
        "TOONFORGE_EXPRESSIVE_LIPSYNC",
        "TOONFORGE_CONVERSATIONAL_FACIAL_REACTIONS",
        "TOONFORGE_NATURAL_FINGER_CURVATURE",
        "TOONFORGE_EXPRESSIVE_HAND_POSES",
        "TOONFORGE_NATURAL_WRIST_COORDINATION",
        "TOONFORGE_PERSONALITY_HAND_MOTION",
        "TOONFORGE_EMOTIONAL_FINGER_MOTION",
        "TOONFORGE_CONVERSATIONAL_HAND_VARIATION",
        "TOONFORGE_MUTUAL_CONVERSATIONAL_ATTENTION",
        "TOONFORGE_NATURAL_CONVERSATIONAL_PLACEMENT",
        "TOONFORGE_INTELLIGENT_CONVERSATIONAL_DISTANCE",
        "TOONFORGE_SPEAKER_BODY_ORIENTATION",
        "TOONFORGE_COORDINATED_LISTENER_REACTIONS",
        "TOONFORGE_INTERACTION_GESTURES",
        "TOONFORGE_ADAPTIVE_TRAJECTORY_SMOOTHING",
        "TOONFORGE_SECONDARY_BODY_MOTION",
        "TOONFORGE_ANTICIPATION_FOLLOW_THROUGH",
        "TOONFORGE_NATURAL_ANIMATION_TIMING",
        "TOONFORGE_CROSS_CONTROLLER_SYNCHRONIZATION",
        "TOONFORGE_INTELLIGENT_GESTURE_VARIATION",
        "TOONFORGE_DIALOGUE_GESTURE_TIMING",
        "TOONFORGE_NATURAL_MOVEMENT_ASYMMETRY",
        "TOONFORGE_GESTURE_REPETITION_REDUCTION",
        "TOONFORGE_EMOTIONAL_MOVEMENT_EMPHASIS",
        "TOONFORGE_WHOLE_BODY_ANIMATION_POLISH",
    )

    @classmethod
    def resolve(cls, environment=None):

        source = (
            os.environ
            if environment is None
            else environment
        )

        master = EmotionalAnimationConfig.read_flag(
            source,
            cls.MASTER,
            True
        )

        resolved = {
            name: EmotionalAnimationConfig.read_flag(
                source,
                name,
                master
            )
            for name in cls.FEATURES
        }

        return {
            "master_enabled": master,
            "features": resolved,
            "enabled_features": sum(resolved.values()),
            "total_features": len(resolved)
        }

    @classmethod
    def production_environment(cls, environment=None):

        result = dict(
            os.environ
            if environment is None
            else environment
        )

        config = cls.resolve(result)

        result[cls.MASTER] = (
            "1" if config["master_enabled"] else "0"
        )

        for name, enabled in config["features"].items():

            result[name] = "1" if enabled else "0"

        EmotionalAnimationConfig(result)

        return result


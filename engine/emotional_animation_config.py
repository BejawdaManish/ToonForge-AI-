import os


class EmotionalAnimationConfig:

    MASTER = "TOONFORGE_EMOTIONAL_ANIMATION"

    FEATURES = {
        "walking": "TOONFORGE_EMOTIONAL_WALKING",
        "turning": "TOONFORGE_EMOTIONAL_TURNING",
        "gestures": "TOONFORGE_EMOTIONAL_GESTURES",
        "posture": "TOONFORGE_EMOTIONAL_POSTURE",
        "reactions": "TOONFORGE_EMOTIONAL_REACTIONS"
    }

    def __init__(self, environment=None):

        environment = (
            os.environ
            if environment is None
            else environment
        )

        self.master_enabled = self.read_flag(
            environment, self.MASTER, False
        )

        self.features = {
            feature: self.read_flag(
                environment,
                variable,
                self.master_enabled
            )
            for feature, variable in self.FEATURES.items()
        }

    @staticmethod
    def read_flag(environment, name, default=False):

        value = environment.get(name)

        if value is None:
            return default

        if value not in ("0", "1"):
            raise ValueError(
                f"Invalid configuration: {name}={value}"
            )

        return value == "1"

    def enabled(self, feature):

        if feature not in self.features:
            raise ValueError(
                f"Unknown emotional feature: {feature}"
            )

        return self.features[feature]

    def resolve_movement(self, mode, instruction):

        if mode not in ("walking", "turning"):
            raise ValueError("Unsupported movement mode")

        if "emotion_movement" in instruction:

            value = instruction["emotion_movement"]

            if type(value) is not bool:
                raise ValueError("Invalid emotion movement flag")

            return value

        return self.enabled(mode)

    def statistics(self):

        return {
            "master_enabled": self.master_enabled,
            "features": dict(self.features),
            "enabled_features": sum(self.features.values()),
            "individual_overrides": True,
            "explicit_movement_override": True
        }

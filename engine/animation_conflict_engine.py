from animation_layer_registry import AnimationLayerRegistry


class AnimationConflictEngine:

    CHANNEL_ALIASES = {
        "arms.rotation": {
            "shoulders.rotation",
            "elbows.rotation",
            "wrists.rotation"
        }
    }

    COMPOSITION_MODES = {
        "head.rotation": "additive",
        "torso.rotation": "bounded_additive",
        "shoulders.rotation": "quaternion_additive",
        "eyes.scale": "multiplicative",
        "brows.rotation": "weighted_blend",
        "brows.location": "weighted_blend"
    }

    def __init__(self):

        self.registry = AnimationLayerRegistry

    def expand_channels(self, channels):

        expanded = set()

        for channel in channels:

            expanded.update(
                self.CHANNEL_ALIASES.get(
                    channel, {channel}
                )
            )

        return expanded

    def detect_conflicts(self):

        ownership = {}

        for layer in self.registry.ordered_layers():

            channels = self.expand_channels(
                self.registry.LAYERS[layer]["channels"]
            )

            for channel in sorted(channels):

                ownership.setdefault(
                    channel, []
                ).append(layer)

        conflicts = {}

        for channel, owners in sorted(ownership.items()):

            if len(owners) <= 1:
                continue

            conflicts[channel] = {
                "layers": owners,
                "composition": self.COMPOSITION_MODES.get(
                    channel, "unresolved"
                )
            }

        return conflicts

    def validate(self):

        conflicts = self.detect_conflicts()

        unresolved = [
            channel
            for channel, config in conflicts.items()
            if config["composition"] == "unresolved"
        ]

        return {
            "layers": len(self.registry.LAYERS),
            "shared_channels": len(conflicts),
            "resolved_policies": (
                len(conflicts) - len(unresolved)
            ),
            "unresolved_conflicts": len(unresolved),
            "conflicts": conflicts,
            "failed": len(unresolved)
        }


if __name__ == "__main__":

    engine = AnimationConflictEngine()

    result = engine.validate()

    print("=" * 60)
    print("ANIMATION CHANNEL CONFLICT ANALYSIS")
    print("=" * 60)

    for channel, config in result["conflicts"].items():

        print("CHANNEL:", channel)

        print(
            "LAYERS:",
            " -> ".join(config["layers"])
        )

        print(
            "COMPOSITION:",
            config["composition"]
        )

        print("-" * 40)

    assert result["shared_channels"] == 6
    assert result["unresolved_conflicts"] == 0

    for key, value in result.items():

        if key != "conflicts":
            print(key.upper(), ":", value)

    print("TOONFORGE ANIMATION CONFLICT ANALYSIS SUCCESS")

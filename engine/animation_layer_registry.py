class AnimationLayerRegistry:

    LAYERS = {
        "base_animation": {
            "priority": 0,
            "channels": {
                "head.rotation",
                "torso.rotation",
                "arms.rotation",
                "eyes.scale",
                "brows.rotation",
                "brows.location",
                "mouth.scale"
            }
        },

        "listener_reactions": {
            "priority": 10,
            "channels": {
                "head.rotation",
                "torso.rotation",
                "eyes.scale",
                "brows.rotation",
                "brows.location"
            }
        },

        "pelvis_movement": {
            "priority": 20,
            "channels": {
                "pelvis.location",
                "pelvis.rotation"
            }
        },

        "idle_movement": {
            "priority": 30,
            "channels": {
                "torso.location",
                "torso.rotation",
                "shoulders.rotation"
            }
        },

        "body_orientation": {
            "priority": 40,
            "channels": {
                "head.rotation",
                "torso.rotation"
            }
        },

        "eye_gaze": {
            "priority": 50,
            "channels": {
                "gaze.rotation"
            }
        }
    }

    PROTECTED_CHANNELS = {
        "root.location",
        "root.rotation",
        "root.scale",
        "feet.location",
        "feet.rotation"
    }

    @classmethod
    def ordered_layers(cls):

        return sorted(
            cls.LAYERS,
            key=lambda name: cls.LAYERS[name]["priority"]
        )

    @classmethod
    def can_modify(cls, layer, channel):

        if layer not in cls.LAYERS:
            raise ValueError(f"Unknown layer: {layer}")

        if channel in cls.PROTECTED_CHANNELS:
            return False

        return channel in cls.LAYERS[layer]["channels"]

    @classmethod
    def channel_owners(cls, channel):

        return [
            layer
            for layer in cls.ordered_layers()
            if cls.can_modify(layer, channel)
        ]

    @classmethod
    def shared_channels(cls):

        channels = set()

        for config in cls.LAYERS.values():
            channels.update(config["channels"])

        return {
            channel: cls.channel_owners(channel)
            for channel in sorted(channels)
            if len(cls.channel_owners(channel)) > 1
        }

    @classmethod
    def validate(cls):

        priorities = [
            config["priority"]
            for config in cls.LAYERS.values()
        ]

        assert len(priorities) == len(set(priorities))

        for layer in cls.LAYERS:

            assert not (
                cls.LAYERS[layer]["channels"]
                & cls.PROTECTED_CHANNELS
            )

        return True


if __name__ == "__main__":

    registry = AnimationLayerRegistry

    assert registry.validate()

    print("=" * 60)
    print("FULL BODY ANIMATION LAYER REGISTRY")
    print("=" * 60)

    for layer in registry.ordered_layers():

        print(
            registry.LAYERS[layer]["priority"],
            layer.upper()
        )

    print("\nSHARED ANIMATION CHANNELS")

    for channel, owners in registry.shared_channels().items():

        print(channel, ":", " -> ".join(owners))

    print("\nTOTAL LAYERS:", len(registry.LAYERS))
    print("PROTECTED CHANNELS:", len(registry.PROTECTED_CHANNELS))
    print("FAILED: 0")
    print("TOONFORGE ANIMATION LAYER REGISTRY SUCCESS")
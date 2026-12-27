import math

from mathutils import Vector


class UniversalCinematicLightingEngine:

    PROFILE_VERSION = 1

    ROLES = {
        "key": "Room_Key",
        "fill": "Room_Fill",
        "rim": "Room_Rim"
    }

    @staticmethod
    def vector(value):

        values = tuple(float(v) for v in value)

        if len(values) != 3:

            raise ValueError(
                "Expected three-dimensional vector"
            )

        if not all(math.isfinite(v) for v in values):

            raise ValueError(
                "Non-finite vector"
            )

        return Vector(values)

    @classmethod
    def collect(cls, scene):

        lights = {}

        for role, name in cls.ROLES.items():

            obj = scene.objects.get(name)

            if obj is None or obj.type != "LIGHT":

                raise RuntimeError(
                    f"Required light missing: {name}"
                )

            if obj.data.type != "AREA":

                raise RuntimeError(
                    f"Unsupported light type: {name}"
                )

            if (
                obj.parent
                or obj.constraints
                or obj.animation_data
                or obj.data.animation_data
                or obj.data.users != 1
            ):

                raise RuntimeError(
                    f"Protected light: {name}"
                )

            lights[role] = obj

        return lights

    @classmethod
    def validate_profile(cls, profile):

        if set(profile) != set(cls.ROLES):

            raise ValueError(
                "Invalid cinematic lighting roles"
            )

        validated = {}

        for role, settings in profile.items():

            required = {
                "location",
                "target",
                "energy",
                "size",
                "color"
            }

            if set(settings) != required:

                raise ValueError(
                    f"Invalid settings: {role}"
                )

            location = cls.vector(
                settings["location"]
            )

            target = cls.vector(
                settings["target"]
            )

            color = cls.vector(
                settings["color"]
            )

            energy = float(settings["energy"])

            size = float(settings["size"])

            if (
                not math.isfinite(energy)
                or energy <= 0
                or energy > 10000
            ):

                raise ValueError(
                    f"Invalid energy: {role}"
                )

            if (
                not math.isfinite(size)
                or size <= 0
                or size > 30
            ):

                raise ValueError(
                    f"Invalid size: {role}"
                )

            if any(
                value < 0 or value > 1
                for value in color
            ):

                raise ValueError(
                    f"Invalid color: {role}"
                )

            if (target - location).length < 0.001:

                raise ValueError(
                    f"Invalid light direction: {role}"
                )

            validated[role] = {
                "location": location,
                "target": target,
                "energy": energy,
                "size": size,
                "color": color
            }

        return validated

    @staticmethod
    def snapshot(obj):

        return {
            "location": obj.location.copy(),
            "rotation": obj.rotation_euler.copy(),
            "rotation_mode": obj.rotation_mode,
            "energy": obj.data.energy,
            "size": obj.data.size,
            "color": tuple(obj.data.color)
        }

    @classmethod
    def apply(cls, scene, profile):

        settings = cls.validate_profile(profile)

        lights = cls.collect(scene)

        originals = {
            role: cls.snapshot(obj)
            for role, obj in lights.items()
        }

        try:

            for role, obj in lights.items():

                values = settings[role]

                obj.location = values["location"]

                direction = (
                    values["target"] - obj.location
                )

                obj.rotation_mode = "XYZ"

                obj.rotation_euler = (
                    direction.to_track_quat(
                        "-Z", "Y"
                    ).to_euler()
                )

                obj.data.energy = values["energy"]

                obj.data.size = values["size"]

                obj.data.color = values["color"]

        except Exception:

            for role, obj in lights.items():

                original = originals[role]

                obj.location = original["location"]

                obj.rotation_mode = (
                    original["rotation_mode"]
                )

                obj.rotation_euler = (
                    original["rotation"]
                )

                obj.data.energy = original["energy"]

                obj.data.size = original["size"]

                obj.data.color = original["color"]

            raise

        return {
            "profile_version": cls.PROFILE_VERSION,
            "lights_updated": len(lights),
            "total_energy": sum(
                obj.data.energy
                for obj in lights.values()
            ),
            "lights": {
                role: {
                    "name": obj.name,
                    "energy": obj.data.energy,
                    "size": obj.data.size,
                    "color": list(obj.data.color),
                    "location": list(obj.location),
                    "rotation": list(obj.rotation_euler)
                }
                for role, obj in lights.items()
            },
            "failed": 0
        }

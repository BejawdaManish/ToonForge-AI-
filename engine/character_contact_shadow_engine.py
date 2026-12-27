from universal_cinematic_lighting_engine import (
    UniversalCinematicLightingEngine
)


class CharacterContactShadowEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "performance": {
            "shadow_ray_count": 2,
            "shadow_step_count": 6,
            "jitter": True
        },
        "balanced": {
            "shadow_ray_count": 3,
            "shadow_step_count": 8,
            "jitter": True
        },
        "quality": {
            "shadow_ray_count": 4,
            "shadow_step_count": 12,
            "jitter": True
        }
    }

    @classmethod
    def supported_profiles(cls):

        return tuple(cls.PROFILES)

    @classmethod
    def apply(cls, scene, profile="balanced"):

        if profile not in cls.PROFILES:

            raise ValueError(
                f"Unsupported shadow profile: {profile}"
            )

        if scene.render.engine != "BLENDER_EEVEE_NEXT":

            raise RuntimeError(
                "Contact shadow enhancement requires EEVEE"
            )

        settings = cls.PROFILES[profile]

        lights = (
            UniversalCinematicLightingEngine.collect(scene)
        )

        eevee = scene.eevee

        required = (
            "shadow_ray_count",
            "shadow_step_count"
        )

        for name in required:

            if not hasattr(eevee, name):

                raise RuntimeError(
                    f"Missing EEVEE shadow setting: {name}"
                )

        for role, obj in lights.items():

            for name in (
                "use_shadow",
                "use_shadow_jitter"
            ):

                if not hasattr(obj.data, name):

                    raise RuntimeError(
                        f"Missing light setting: {role}/{name}"
                    )

        original_settings = {
            name: getattr(eevee, name)
            for name in required
        }

        original_lights = {
            role: {
                "use_shadow": obj.data.use_shadow,
                "use_shadow_jitter": (
                    obj.data.use_shadow_jitter
                )
            }
            for role, obj in lights.items()
        }

        try:

            for name in required:

                setattr(
                    eevee,
                    name,
                    settings[name]
                )

                if getattr(eevee, name) != settings[name]:

                    raise RuntimeError(
                        f"Shadow setting rejected: {name}"
                    )

            for role, obj in lights.items():

                obj.data.use_shadow = True

                obj.data.use_shadow_jitter = (
                    settings["jitter"]
                )

                if not obj.data.use_shadow:

                    raise RuntimeError(
                        f"Shadow activation failed: {role}"
                    )

                if (
                    obj.data.use_shadow_jitter
                    != settings["jitter"]
                ):

                    raise RuntimeError(
                        f"Shadow jitter activation failed: {role}"
                    )

        except Exception:

            for name, value in original_settings.items():

                setattr(eevee, name, value)

            for role, obj in lights.items():

                for name, value in (
                    original_lights[role].items()
                ):

                    setattr(obj.data, name, value)

            raise

        return {
            "profile_version": cls.PROFILE_VERSION,
            "shadow_profile": profile,
            "shadow_ray_count": (
                eevee.shadow_ray_count
            ),
            "shadow_step_count": (
                eevee.shadow_step_count
            ),
            "shadow_lights": len(lights),
            "jitter_enabled": settings["jitter"],
            "lights": {
                role: {
                    "name": obj.name,
                    "shadow_enabled": (
                        obj.data.use_shadow
                    ),
                    "jitter_enabled": (
                        obj.data.use_shadow_jitter
                    )
                }
                for role, obj in lights.items()
            },
            "failed": 0
        }

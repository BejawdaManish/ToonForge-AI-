from character_contact_shadow_engine import (
    CharacterContactShadowEngine
)

from universal_cinematic_lighting_engine import (
    UniversalCinematicLightingEngine
)


class GPULightingOptimizationEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "performance": {
            "samples": 32,
            "shadow_profile": "performance"
        },
        "balanced": {
            "samples": 64,
            "shadow_profile": "balanced"
        },
        "quality": {
            "samples": 128,
            "shadow_profile": "quality"
        }
    }

    @classmethod
    def supported_profiles(cls):

        return tuple(cls.PROFILES)

    @classmethod
    def apply(cls, scene, profile="balanced"):

        if profile not in cls.PROFILES:

            raise ValueError(
                f"Unsupported GPU profile: {profile}"
            )

        if scene.render.engine != "BLENDER_EEVEE_NEXT":

            raise RuntimeError(
                "GPU lighting optimization requires EEVEE"
            )

        config = cls.PROFILES[profile]

        eevee = scene.eevee

        required = (
            "taa_render_samples",
            "use_raytracing",
            "shadow_ray_count",
            "shadow_step_count",
            "use_shadows"
        )

        for name in required:

            if not hasattr(eevee, name):

                raise RuntimeError(
                    f"Missing EEVEE setting: {name}"
                )

        lights = (
            UniversalCinematicLightingEngine.collect(
                scene
            )
        )

        originals = {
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

            eevee.taa_render_samples = config["samples"]

            eevee.use_raytracing = False

            eevee.use_shadows = True

            shadow_report = (
                CharacterContactShadowEngine.apply(
                    scene,
                    config["shadow_profile"]
                )
            )

            if (
                eevee.taa_render_samples
                != config["samples"]
            ):

                raise RuntimeError(
                    "Render sample configuration rejected"
                )

            if eevee.use_raytracing:

                raise RuntimeError(
                    "Ray tracing remains enabled"
                )

            if not eevee.use_shadows:

                raise RuntimeError(
                    "Global shadows are disabled"
                )

        except Exception:

            for name, value in originals.items():

                setattr(eevee, name, value)

            for role, obj in lights.items():

                for name, value in (
                    original_lights[role].items()
                ):

                    setattr(obj.data, name, value)

            raise

        return {
            "profile_version": cls.PROFILE_VERSION,
            "gpu_profile": profile,
            "render_engine": scene.render.engine,
            "render_samples": eevee.taa_render_samples,
            "raytracing_enabled": eevee.use_raytracing,
            "shadows_enabled": eevee.use_shadows,
            "shadow_ray_count": eevee.shadow_ray_count,
            "shadow_step_count": eevee.shadow_step_count,
            "shadow_report": shadow_report,
            "lights": len(lights),
            "failed": 0
        }

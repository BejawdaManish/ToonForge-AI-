import math

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)


class CharacterSafeZoneEngine:

    DEFAULT_MARGIN = 0.25

    @classmethod
    def capture(
        cls,
        scene,
        collections,
        margin=DEFAULT_MARGIN,
        frame_step=1
    ):

        import bpy

        if not math.isfinite(margin) or margin < 0:

            raise ValueError("Invalid safety margin")

        if type(frame_step) is not int or frame_step < 1:

            raise ValueError("Invalid frame step")

        collections = list(collections)

        if not collections:

            raise ValueError("No character collections")

        original_frame = scene.frame_current
        original_subframe = scene.frame_subframe

        spatial = EnvironmentSpatialMappingEngine

        frames = list(range(
            scene.frame_start,
            scene.frame_end + 1,
            frame_step
        ))

        if frames[-1] != scene.frame_end:

            frames.append(scene.frame_end)

        actors = {}

        for collection in collections:

            objects = [
                obj for obj in collection.all_objects
                if obj.type in spatial.GEOMETRY_TYPES
                and not obj.hide_render
            ]

            if not objects:

                raise ValueError(
                    f"No visible geometry: {collection.name}"
                )

            actors[collection.name] = {
                "objects": objects,
                "samples": {
                    obj.name: []
                    for obj in objects
                }
            }

        try:

            for frame in frames:

                scene.frame_set(frame)

                depsgraph = (
                    bpy.context.evaluated_depsgraph_get()
                )

                for actor in actors.values():

                    for obj in actor["objects"]:

                        bounds = spatial.object_bounds(
                            obj, depsgraph
                        )

                        actor["samples"][obj.name].append(
                            bounds
                        )

        finally:

            scene.frame_set(
                original_frame,
                subframe=original_subframe
            )

        zones = {}

        for name, actor in actors.items():

            parts = {}

            for object_name, samples in (
                actor["samples"].items()
            ):

                swept = spatial.merge(samples)

                parts[object_name] = spatial.expand(
                    swept, margin
                )

            zones[name] = {
                "bounds": spatial.merge(parts.values()),
                "parts": parts,
                "geometry_objects": len(parts)
            }

        return {
            "actors": zones,
            "margin": margin,
            "sampled_frames": len(frames),
            "frame_step": frame_step,
            "frame_start": frames[0],
            "frame_end": frames[-1]
        }

    @staticmethod
    def conflicts(bounds, safe_zones):

        spatial = EnvironmentSpatialMappingEngine

        conflicts = []

        for name, actor in safe_zones["actors"].items():

            if not spatial.overlaps(
                bounds, actor["bounds"]
            ):

                continue

            for part, zone in actor["parts"].items():

                if spatial.overlaps(bounds, zone):

                    conflicts.append({
                        "actor": name,
                        "part": part
                    })

        return conflicts

    @classmethod
    def is_safe(cls, bounds, safe_zones):

        return not cls.conflicts(bounds, safe_zones)

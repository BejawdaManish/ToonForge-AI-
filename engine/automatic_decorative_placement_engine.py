import bpy
import time

from context_aware_prop_placement_engine import (
    ContextAwarePropPlacementEngine
)

from decorative_prop_geometry_engine import (
    DecorativePropGeometryEngine
)

from decorative_support_surface_engine import (
    DecorativeSupportSurfaceEngine
)

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)

from environment_group_transformation_engine import (
    EnvironmentGroupTransformationEngine
)

from character_safe_zone_engine import (
    CharacterSafeZoneEngine
)

from intelligent_furniture_placement_engine import (
    IntelligentFurniturePlacementEngine
)

from environment_clearance_validator import (
    EnvironmentClearanceValidator
)


class AutomaticDecorativePlacementEngine:

    PROFILE_VERSION = 1

    MAX_PROPS = 4

    @classmethod
    def populate(
        cls,
        scene,
        environment,
        margin=.25,
        max_props=None
    ):

        started = time.perf_counter()

        if max_props is None:
            max_props = cls.MAX_PROPS

        if type(max_props) is not int or max_props < 0:
            raise ValueError("Invalid maximum prop count")

        spatial = EnvironmentSpatialMappingEngine
        context = ContextAwarePropPlacementEngine
        geometry = DecorativePropGeometryEngine
        transform = EnvironmentGroupTransformationEngine
        furniture = IntelligentFurniturePlacementEngine
        validator = EnvironmentClearanceValidator

        props = context.recommended_props(environment)

        actors = [
            collection
            for collection in bpy.data.collections
            if collection.name.startswith("Actor_")
            and any(
                scene.objects.get(obj.name) is not None
                for obj in collection.all_objects
            )
        ]

        if not actors:
            raise RuntimeError("Character collections missing")

        zones = CharacterSafeZoneEngine.capture(
            scene,
            actors,
            margin=margin,
            frame_step=1
        )

        depsgraph = bpy.context.evaluated_depsgraph_get()

        surfaces = DecorativeSupportSurfaceEngine.collect(
            scene, environment, depsgraph
        )

        originals = {
            obj.name: obj.matrix_world.copy()
            for obj in scene.objects
        }

        original_names = set(originals)

        if any(
            obj.get("toonforge_generated_prop")
            for obj in scene.objects
        ):
            raise RuntimeError(
                "Decorative placement already executed"
            )

        results = []
        generated = []

        try:

            for prop in props[:max_props]:

                placed = False

                for surface in surfaces:

                    depsgraph = (
                        bpy.context.evaluated_depsgraph_get()
                    )

                    mapping = spatial.scene_map(
                        scene, depsgraph
                    )

                    occupied = {
                        name: item["bounds"]
                        for name, item in mapping.items()
                        if item["environment_object"]
                        and name != surface["object"]
                        and validator.classify(
                            name, item["bounds"]
                        ) != "ground_support"
                    }

                    plan = context.plan(
                        environment,
                        prop,
                        geometry.dimensions(prop),
                        surface["bounds"],
                        zones,
                        occupied,
                        edge_margin=.08,
                        spacing=.04,
                        step=.10 if not surface[
                            "ground_surface"
                        ] else .25
                    )

                    if not plan["accepted"]:
                        continue

                    bounds = plan["bounds"]

                    position = (
                        bounds["center"][0],
                        bounds["center"][1],
                        bounds["min"][2]
                    )

                    group = (
                        surface["group"]
                        or f"generated_prop_{environment}_{prop}"
                    )

                    category = (
                        surface["category"]
                        or "decorative"
                    )

                    objects = geometry.build(
                        prop,
                        position,
                        group,
                        category
                    )

                    bpy.context.view_layer.update()

                    depsgraph = (
                        bpy.context.evaluated_depsgraph_get()
                    )

                    actual = transform.group_bounds(
                        objects, depsgraph
                    )

                    check = furniture.evaluate(
                        actual,
                        zones,
                        occupied,
                        plan["surface_region"],
                        spacing=.04
                    )

                    grounded = abs(
                        actual["min"][2]
                        - surface["bounds"]["max"][2]
                    ) <= .0001

                    if not check["safe"] or not grounded:

                        for obj in objects:

                            bpy.data.objects.remove(
                                obj, do_unlink=True
                            )

                        bpy.context.view_layer.update()

                        continue

                    for obj in objects:

                        obj["toonforge_generated_prop"] = prop

                        obj["toonforge_support_surface"] = (
                            surface["object"]
                        )

                    generated.extend(objects)

                    results.append({
                        "prop": prop,
                        "status": "placed",
                        "surface": surface["object"],
                        "group": group,
                        "objects": len(objects),
                        "bounds": actual,
                        "grounded": grounded
                    })

                    placed = True

                    break

                if not placed:

                    results.append({
                        "prop": prop,
                        "status": "skipped",
                        "reason": "no_safe_support_position"
                    })

            bpy.context.view_layer.update()

            depsgraph = bpy.context.evaluated_depsgraph_get()

            mapping = spatial.scene_map(
                scene, depsgraph
            )

            final = validator.validate_environment(
                mapping, zones
            )

            if not final["passed"]:

                raise RuntimeError(
                    "Decorative placement clearance failed"
                )

            protected_checks = 0

            for name, matrix in originals.items():

                obj = scene.objects.get(name)

                if obj is None:

                    raise RuntimeError(
                        f"Protected object missing: {name}"
                    )

                error = max(
                    abs(
                        obj.matrix_world[i][j]
                        - matrix[i][j]
                    )
                    for i in range(4)
                    for j in range(4)
                )

                if error > 1e-5:

                    raise RuntimeError(
                        f"Protected object changed: {name}"
                    )

                protected_checks += 1

        except Exception:

            for obj in list(scene.objects):

                if obj.name not in original_names:

                    bpy.data.objects.remove(
                        obj, do_unlink=True
                    )

            bpy.context.view_layer.update()

            raise

        return {
            "profile_version": cls.PROFILE_VERSION,
            "environment": environment,
            "support_surfaces": len(surfaces),
            "requested_props": len(props[:max_props]),
            "placed_props": sum(
                item["status"] == "placed"
                for item in results
            ),
            "skipped_props": sum(
                item["status"] == "skipped"
                for item in results
            ),
            "generated_objects": len(generated),
            "sampled_frames": zones["sampled_frames"],
            "protected_object_checks": protected_checks,
            "final_conflicts": final["potential_conflicts"],
            "placements": results,
            "execution_time": round(
                time.perf_counter() - started, 3
            ),
            "failed": 0
        }

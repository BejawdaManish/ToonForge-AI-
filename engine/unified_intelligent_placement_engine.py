import bpy
import math
import time

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)

from character_safe_zone_engine import (
    CharacterSafeZoneEngine
)

from intelligent_furniture_placement_engine import (
    IntelligentFurniturePlacementEngine
)

from environment_group_transformation_engine import (
    EnvironmentGroupTransformationEngine
)

from environment_clearance_validator import (
    EnvironmentClearanceValidator
)

from camera_aware_object_visibility_engine import (
    CameraAwareObjectVisibilityEngine
)


class UnifiedIntelligentPlacementEngine:

    PROFILE_VERSION = 1

    @classmethod
    def optimize(
        cls,
        scene,
        region,
        margin=.25,
        spacing=.15,
        max_distance=3.0,
        step=.25
    ):

        started = time.perf_counter()

        spatial = EnvironmentSpatialMappingEngine
        transform = EnvironmentGroupTransformationEngine
        furniture = IntelligentFurniturePlacementEngine
        validator = EnvironmentClearanceValidator
        visibility = CameraAwareObjectVisibilityEngine

        spatial.validate_bounds(region)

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

            raise RuntimeError(
                "Character collections missing"
            )

        groups = transform.collect_groups(scene)

        if not groups:

            raise RuntimeError(
                "No registered environment groups"
            )

        zones = CharacterSafeZoneEngine.capture(
            scene,
            actors,
            margin=margin,
            frame_step=1
        )

        depsgraph = bpy.context.evaluated_depsgraph_get()

        mapping = spatial.scene_map(
            scene, depsgraph
        )

        initial_validation = validator.validate_environment(
            mapping, zones
        )

        cameras = [
            obj for obj in scene.objects
            if obj.type == "CAMERA"
        ]

        if not cameras:

            raise RuntimeError("Production cameras missing")

        movable_names = {
            obj.name
            for objects in groups.values()
            for obj in objects
        }

        originals = {
            obj.name: obj.matrix_world.copy()
            for obj in scene.objects
        }

        occupied = {}

        for name, item in mapping.items():

            if not item["environment_object"]:
                continue

            if name in movable_names:
                continue

            if validator.classify(
                name, item["bounds"]
            ) == "ground_support":
                continue

            occupied["fixed:" + name] = item["bounds"]

        for name, objects in groups.items():

            occupied["group:" + name] = (
                transform.group_bounds(
                    objects, depsgraph
                )
            )

        results = []

        try:

            for name, objects in sorted(groups.items()):

                key = "group:" + name

                bounds = occupied.pop(key)

                original_check = furniture.evaluate(
                    bounds,
                    zones,
                    occupied,
                    region,
                    spacing=spacing
                )

                if original_check["safe"]:

                    occupied[key] = bounds

                    results.append({
                        "group": name,
                        "status": "preserved",
                        "objects": len(objects),
                        "offset": (0, 0, 0)
                    })

                    continue

                candidates = []

                for offset in furniture.candidate_offsets(
                    max_distance, step
                ):

                    candidate = furniture.translate(
                        bounds, offset
                    )

                    check = furniture.evaluate(
                        candidate,
                        zones,
                        occupied,
                        region,
                        spacing=spacing
                    )

                    if check["safe"]:

                        candidates.append({
                            "bounds": candidate,
                            "offset": offset
                        })

                    if len(candidates) >= 24:
                        break

                if not candidates:

                    occupied[key] = bounds

                    results.append({
                        "group": name,
                        "status": "unresolved",
                        "reason": original_check["reason"]
                    })

                    continue

                ranked = visibility.rank_candidates(
                    scene,
                    cameras,
                    candidates
                )

                selected = ranked[0]

                moved = transform.translate(
                    objects,
                    selected["offset"]
                )

                depsgraph = (
                    bpy.context.evaluated_depsgraph_get()
                )

                actual = transform.group_bounds(
                    objects, depsgraph
                )

                verified = furniture.evaluate(
                    actual,
                    zones,
                    occupied,
                    region,
                    spacing=spacing
                )

                if not verified["safe"]:

                    raise RuntimeError(
                        f"Relocation verification failed: {name}"
                    )

                occupied[key] = actual

                results.append({
                    "group": name,
                    "status": "relocated",
                    "objects": len(objects),
                    "offset": selected["offset"],
                    "visibility_score": selected[
                        "visibility"
                    ]["visibility_score"],
                    "transform_error": moved[
                        "max_transform_error"
                    ]
                })

            depsgraph = (
                bpy.context.evaluated_depsgraph_get()
            )

            final_mapping = spatial.scene_map(
                scene, depsgraph
            )

            final_validation = (
                validator.validate_environment(
                    final_mapping, zones
                )
            )

            protected_checks = 0

            for obj in scene.objects:

                if obj.name in movable_names:
                    continue

                original = originals[obj.name]

                error = max(
                    abs(
                        obj.matrix_world[i][j]
                        - original[i][j]
                    )
                    for i in range(4)
                    for j in range(4)
                )

                if error > 1e-5:

                    raise RuntimeError(
                        f"Protected object changed: {obj.name}"
                    )

                protected_checks += 1

            unresolved = sum(
                item["status"] == "unresolved"
                for item in results
            )

            if unresolved or not final_validation["passed"]:

                raise RuntimeError(
                    "Intelligent placement could not "
                    "resolve all clearance conflicts"
                )

        except Exception:

            for objects in groups.values():

                for obj in objects:

                    obj.matrix_world = originals[obj.name]

            bpy.context.view_layer.update()

            raise

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actors": len(actors),
            "sampled_frames": zones["sampled_frames"],
            "registered_groups": len(groups),
            "preserved_groups": sum(
                item["status"] == "preserved"
                for item in results
            ),
            "relocated_groups": sum(
                item["status"] == "relocated"
                for item in results
            ),
            "unresolved_groups": unresolved,
            "initial_conflicts": initial_validation[
                "potential_conflicts"
            ],
            "final_conflicts": final_validation[
                "potential_conflicts"
            ],
            "protected_object_checks": protected_checks,
            "placements": results,
            "execution_time": round(
                time.perf_counter() - started, 3
            ),
            "failed": 0
        }

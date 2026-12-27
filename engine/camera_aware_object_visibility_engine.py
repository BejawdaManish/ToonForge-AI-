import math
from itertools import product

from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)


class CameraAwareObjectVisibilityEngine:

    @staticmethod
    def corners(bounds):

        EnvironmentSpatialMappingEngine.validate_bounds(
            bounds
        )

        return [
            Vector(point)
            for point in product(*[
                (bounds["min"][i], bounds["max"][i])
                for i in range(3)
            ])
        ]

    @classmethod
    def evaluate(cls, scene, camera, bounds):

        if camera is None or camera.type != "CAMERA":

            raise ValueError("Invalid camera")

        projected = [
            world_to_camera_view(scene, camera, point)
            for point in cls.corners(bounds)
        ]

        near = camera.data.clip_start
        far = camera.data.clip_end

        if (
            all(point.z < near for point in projected)
            or all(point.z > far for point in projected)
        ):

            return {
                "visible": False,
                "fully_visible": False,
                "visibility_ratio": 0.0,
                "screen_coverage": 0.0,
                "reason": "outside_depth_range"
            }

        if any(
            point.z < near or point.z > far
            for point in projected
        ):

            return {
                "visible": False,
                "fully_visible": False,
                "visibility_ratio": 0.0,
                "screen_coverage": 0.0,
                "reason": "depth_clipping_uncertain"
            }

        xmin = min(point.x for point in projected)
        xmax = max(point.x for point in projected)

        ymin = min(point.y for point in projected)
        ymax = max(point.y for point in projected)

        width = max(0.0, xmax - xmin)
        height = max(0.0, ymax - ymin)

        area = width * height

        clipped_width = max(
            0.0,
            min(1.0, xmax) - max(0.0, xmin)
        )

        clipped_height = max(
            0.0,
            min(1.0, ymax) - max(0.0, ymin)
        )

        clipped_area = (
            clipped_width * clipped_height
        )

        ratio = (
            min(1.0, clipped_area / area)
            if area > 1e-12 else 0.0
        )

        fully_visible = (
            xmin >= 0.0
            and xmax <= 1.0
            and ymin >= 0.0
            and ymax <= 1.0
        )

        return {
            "visible": clipped_area > 0.0,
            "fully_visible": (
                fully_visible and clipped_area > 0.0
            ),
            "visibility_ratio": ratio,
            "screen_coverage": clipped_area,
            "screen_bounds": {
                "min": (xmin, ymin),
                "max": (xmax, ymax)
            },
            "reason": (
                "in_frame"
                if clipped_area > 0.0
                else "outside_frame"
            )
        }

    @classmethod
    def evaluate_cameras(
        cls, scene, cameras, bounds
    ):

        results = {}

        for camera in cameras:

            results[camera.name] = cls.evaluate(
                scene, camera, bounds
            )

        if not results:

            raise ValueError("No cameras supplied")

        visible = sum(
            item["visible"]
            for item in results.values()
        )

        return {
            "cameras": results,
            "camera_count": len(results),
            "visible_cameras": visible,
            "visibility_score": sum(
                item["visibility_ratio"]
                for item in results.values()
            ) / len(results),
            "visible_in_any_camera": visible > 0
        }

    @classmethod
    def rank_candidates(
        cls, scene, cameras, candidates
    ):

        cameras = list(cameras)

        ranked = []

        for candidate in candidates:

            visibility = cls.evaluate_cameras(
                scene,
                cameras,
                candidate["bounds"]
            )

            ranked.append({
                **candidate,
                "visibility": visibility
            })

        ranked.sort(
            key=lambda item: (
                -item["visibility"]["visibility_score"],
                -item["visibility"]["visible_cameras"],
                math.sqrt(sum(
                    value ** 2
                    for value in item.get(
                        "offset", (0, 0, 0)
                    )
                ))
            )
        )

        return ranked

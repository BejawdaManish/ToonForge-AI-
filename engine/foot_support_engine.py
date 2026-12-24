import bpy
import math


def cross(o, a, b):

    return (
        (a[0] - o[0]) * (b[1] - o[1])
        - (a[1] - o[1]) * (b[0] - o[0])
    )


def convex_hull(points):

    points = sorted(set(points))

    if len(points) < 3:
        raise RuntimeError("Insufficient support points")

    lower = []

    for point in points:

        while (
            len(lower) >= 2
            and cross(lower[-2], lower[-1], point) <= 0
        ):
            lower.pop()

        lower.append(point)

    upper = []

    for point in reversed(points):

        while (
            len(upper) >= 2
            and cross(upper[-2], upper[-1], point) <= 0
        ):
            upper.pop()

        upper.append(point)

    hull = lower[:-1] + upper[:-1]

    if len(hull) < 3:
        raise RuntimeError("Degenerate support polygon")

    return hull


class FootSupportEngine:

    def __init__(self, actor):

        self.actor = actor

        self.soles = {
            side: actor["objects"][
                f"{side}_Advanced_Sole"
            ]
            for side in ("Left", "Right")
        }

    def evaluate(
        self,
        projection,
        contact_tolerance=0.015
    ):

        if len(projection) != 2:
            raise ValueError("Invalid projection")

        if not all(math.isfinite(v) for v in projection):
            raise ValueError("Non-finite projection")

        if (
            not math.isfinite(contact_tolerance)
            or contact_tolerance <= 0
        ):
            raise ValueError("Invalid contact tolerance")

        bpy.context.view_layer.update()

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        vertices = {}
        heights = {}

        for side, obj in self.soles.items():

            evaluated = obj.evaluated_get(depsgraph)

            points = [
                evaluated.matrix_world @ vertex.co
                for vertex in evaluated.data.vertices
            ]

            if not points:
                raise RuntimeError("Empty sole geometry")

            vertices[side] = points

            heights[side] = min(
                point.z for point in points
            )

        ground = min(heights.values())

        contacts = []
        support_points = []

        for side, points in vertices.items():

            if heights[side] - ground > contact_tolerance:
                continue

            contacts.append(side)

            support_points.extend([
                (float(point.x), float(point.y))
                for point in points
                if point.z <= ground + contact_tolerance
            ])

        polygon = convex_hull(support_points)

        distances = []
        area = 0.0

        for index, a in enumerate(polygon):

            b = polygon[(index + 1) % len(polygon)]

            length = math.hypot(
                b[0] - a[0],
                b[1] - a[1]
            )

            distances.append(
                cross(a, b, projection) / length
            )

            area += a[0] * b[1] - b[0] * a[1]

        margin = min(distances)

        center = (
            sum(p[0] for p in polygon) / len(polygon),
            sum(p[1] for p in polygon) / len(polygon)
        )

        return {
            "character": self.actor["character_id"],
            "polygon": polygon,
            "polygon_vertices": len(polygon),
            "support_area": abs(area) * 0.5,
            "support_center": center,
            "ground_height": ground,
            "foot_heights": heights,
            "contact_feet": contacts,
            "contact_count": len(contacts),
            "projection": tuple(projection),
            "balance_margin": margin,
            "stable": margin >= -1e-6
        }

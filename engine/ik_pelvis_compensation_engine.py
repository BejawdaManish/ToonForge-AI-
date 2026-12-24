import bpy
import math

from mathutils import Vector

from advanced_leg_ik_engine import AdvancedLegIKEngine


class IKPelvisCompensationEngine:

    TOLERANCE = 0.0001

    def __init__(
        self,
        actor,
        maximum_offset=0.25,
        response_speed=10.0
    ):

        if not all(
            math.isfinite(v) and v > 0
            for v in (maximum_offset, response_speed)
        ):
            raise ValueError("Invalid pelvis settings")

        self.actor = actor
        self.root = actor["rig"]["root"]

        self.upper_pelvis = actor["rig"]["pelvis"]

        self.lower_pelvis = actor["leg_rig"].controllers[
            "Leg_Pelvis_Controller"
        ]

        self.ik = AdvancedLegIKEngine(actor)

        self.maximum_offset = maximum_offset
        self.response_speed = response_speed

        self.reset()

    def reset(self):

        self.offset = Vector((0.0, 0.0, 0.0))

    def capture_baseline(self):

        return {
            "upper": self.upper_pelvis.location.copy(),
            "lower": self.lower_pelvis.location.copy()
        }

    @staticmethod
    def bounded(vector, limit):

        if vector.length > limit:
            return vector.normalized() * limit

        return vector.copy()

    @staticmethod
    def local_offset(obj, world_offset):

        transform = (
            obj.parent.matrix_world
            @ obj.matrix_parent_inverse
        ).to_3x3()

        return transform.inverted() @ world_offset

    def calculate_offset(self, targets):

        offset = Vector((0.0, 0.0, 0.0))

        for iteration in range(24):

            previous = offset.copy()

            for side, target in targets.items():

                hip = (
                    self.ik.joints[side]["Hip"]
                    .matrix_world.translation
                    + offset
                )

                upper, lower = self.ik.lengths[side]

                maximum = upper + lower

                minimum = math.sqrt(
                    upper ** 2
                    + lower ** 2
                    + 2.0 * upper * lower
                    * math.cos(math.radians(135.0))
                )

                direction = target.translation - hip
                distance = direction.length

                if distance > maximum:

                    offset += (
                        direction.normalized()
                        * (distance - maximum)
                    )

                elif distance < minimum:

                    if distance <= 1e-8:

                        direction = Vector((0, 0, -1))

                    offset -= (
                        direction.normalized()
                        * (minimum - distance)
                    )

                offset = self.bounded(
                    offset,
                    self.maximum_offset
                )

            if (offset - previous).length < 1e-7:
                break

        return offset

    def apply(
        self,
        targets,
        baseline,
        dt=1.0 / 30.0,
        immediate=False
    ):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        if any(
            side not in self.ik.SIDES
            for side in targets
        ):
            raise ValueError("Invalid target side")

        for target in targets.values():

            if not all(
                math.isfinite(v)
                for row in target
                for v in row
            ):
                raise ValueError("Invalid target")

        original_upper = self.upper_pelvis.location.copy()
        original_lower = self.lower_pelvis.location.copy()
        original_offset = self.offset.copy()

        original_joints = {
            side: {
                name: obj.matrix_basis.copy()
                for name, obj in joints.items()
            }
            for side, joints in self.ik.joints.items()
        }

        root_matrix = self.root.matrix_world.copy()

        try:

            self.upper_pelvis.location = baseline["upper"]
            self.lower_pelvis.location = baseline["lower"]

            bpy.context.view_layer.update()

            upper_start = (
                self.upper_pelvis.matrix_world.translation.copy()
            )

            lower_start = (
                self.lower_pelvis.matrix_world.translation.copy()
            )

            target_offset = self.calculate_offset(targets)

            alpha = (
                1.0 if immediate
                else 1.0 - math.exp(
                    -self.response_speed * dt
                )
            )

            self.offset = self.offset.lerp(
                target_offset, alpha
            )

            self.offset = self.bounded(
                self.offset,
                self.maximum_offset
            )

            self.upper_pelvis.location = (
                Vector(baseline["upper"])
                + self.local_offset(
                    self.upper_pelvis,
                    self.offset
                )
            )

            self.lower_pelvis.location = (
                Vector(baseline["lower"])
                + self.local_offset(
                    self.lower_pelvis,
                    self.offset
                )
            )

            bpy.context.view_layer.update()

            upper_motion = (
                self.upper_pelvis.matrix_world.translation
                - upper_start
            )

            lower_motion = (
                self.lower_pelvis.matrix_world.translation
                - lower_start
            )

            coordination_error = max(
                (upper_motion - self.offset).length,
                (lower_motion - self.offset).length
            )

            results = {
                side: self.ik.solve(side, target)
                for side, target in targets.items()
            }

            root_error = max(
                abs(
                    self.root.matrix_world[r][c]
                    - root_matrix[r][c]
                )
                for r in range(4)
                for c in range(4)
            )

            if max(
                root_error,
                coordination_error
            ) > self.TOLERANCE:

                raise RuntimeError(
                    "Pelvis coordination failed"
                )

            maximum_error = max(
                (
                    result["target_error"]
                    for result in results.values()
                ),
                default=0.0
            )

            return {
                "world_offset": tuple(self.offset),
                "target_offset": tuple(target_offset),
                "offset_magnitude": self.offset.length,
                "coordination_error": coordination_error,
                "root_error": root_error,
                "maximum_target_error": maximum_error,
                "all_targets_reached":
                    maximum_error <= self.TOLERANCE,
                "legs": results
            }

        except Exception:

            self.upper_pelvis.location = original_upper
            self.lower_pelvis.location = original_lower

            self.offset = original_offset

            for side, joints in self.ik.joints.items():

                for name, obj in joints.items():

                    obj.matrix_basis = (
                        original_joints[side][name]
                    )

            bpy.context.view_layer.update()

            raise

    def statistics(self):

        return {
            "coordinated_pelvis_motion": True,
            "vertical_compensation": True,
            "horizontal_compensation": True,
            "bounded_compensation": True,
            "smooth_transitions": True,
            "root_preservation": True,
            "integrated_leg_ik": True,
            "exception_rollback": True
        }

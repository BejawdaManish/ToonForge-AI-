import math

from mathutils import Vector


class AttentionStabilizationEngine:

    def __init__(self, maximum_speed=120.0):

        if not math.isfinite(maximum_speed) or maximum_speed <= 0:
            raise ValueError("Invalid angular speed")

        self.maximum_speed = maximum_speed
        self.states = {}

    def reset(self, actor_id=None):

        if actor_id is None:
            self.states.clear()
        else:
            self.states.pop(actor_id, None)

    def update(self, actor_id, direction, dt):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        target = Vector(direction)

        if len(target) != 3:
            raise ValueError("Expected 3D direction")

        if not all(math.isfinite(v) for v in target):
            raise ValueError("Invalid direction")

        if target.length <= 1e-8:
            raise ValueError("Zero direction")

        target.normalize()

        if actor_id not in self.states:

            self.states[actor_id] = target.copy()

            return {
                "direction": target,
                "angular_change": 0.0,
                "angular_speed": 0.0,
                "limited": False
            }

        previous = self.states[actor_id]

        angle = previous.angle(target)

        maximum_angle = math.radians(
            self.maximum_speed * dt
        )

        limited = angle > maximum_angle

        if not limited:

            result = target.copy()

        else:

            axis = previous.cross(target)

            if axis.length <= 1e-8:
                axis = previous.orthogonal()

            axis.normalize()

            from mathutils import Quaternion

            rotation = Quaternion(
                axis, maximum_angle
            )

            result = rotation @ previous

        result.normalize()

        angular_change = math.degrees(
            previous.angle(result)
        )

        self.states[actor_id] = result.copy()

        return {
            "direction": result,
            "angular_change": angular_change,
            "angular_speed": angular_change / dt,
            "limited": limited
        }

    def statistics(self):

        return {
            "tracked_actors": len(self.states),
            "maximum_speed": self.maximum_speed
        }
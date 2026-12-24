import math

from turning_motion_engine import TurningMotionEngine


class DirectionHeadingEngine:

    EPSILON = 1e-8

    def __init__(self, heading=0.0):

        self.heading = self.normalize(heading)

    @staticmethod
    def normalize(heading):

        if not math.isfinite(heading):
            raise ValueError("Invalid heading")

        return heading % 360.0

    @staticmethod
    def validate_vector(vector):

        values = tuple(float(v) for v in vector)

        if len(values) != 3:
            raise ValueError("Expected three components")

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Invalid vector")

        return values

    def set_heading(self, heading):

        self.heading = self.normalize(heading)

        return self.heading

    def forward(self, heading=None):

        if heading is None:
            heading = self.heading

        yaw = math.radians(self.normalize(heading))

        return (
            math.sin(yaw),
            -math.cos(yaw),
            0.0
        )

    def right(self, heading=None):

        if heading is None:
            heading = self.heading

        yaw = math.radians(self.normalize(heading))

        return (
            math.cos(yaw),
            math.sin(yaw),
            0.0
        )

    def heading_from_direction(self, direction):

        x, y, z = self.validate_vector(direction)

        if math.hypot(x, y) <= self.EPSILON:
            raise ValueError("Undefined horizontal direction")

        return self.normalize(
            math.degrees(math.atan2(x, -y))
        )

    def heading_to_target(self, origin, target):

        origin = self.validate_vector(origin)
        target = self.validate_vector(target)

        direction = tuple(
            target[i] - origin[i]
            for i in range(3)
        )

        if math.hypot(
            direction[0],
            direction[1]
        ) <= self.EPSILON:

            return self.heading

        return self.heading_from_direction(direction)

    def local_to_world(self, vector, heading=None):

        x, y, z = self.validate_vector(vector)

        if heading is None:
            heading = self.heading

        yaw = math.radians(self.normalize(heading))

        c = math.cos(yaw)
        s = math.sin(yaw)

        return (
            c*x - s*y,
            s*x + c*y,
            z
        )

    def world_to_local(self, vector, heading=None):

        if heading is None:
            heading = self.heading

        return self.local_to_world(
            vector,
            -heading
        )

    def heading_error(self, target):

        return TurningMotionEngine.resolve_angle(
            self.heading,
            self.normalize(target),
            "shortest"
        )

    def create_turn(
        self,
        target_heading,
        duration=1.5,
        direction="shortest"
    ):

        return TurningMotionEngine(
            start_heading=self.heading,
            target_heading=target_heading,
            duration=duration,
            direction=direction
        )

    def create_target_turn(
        self,
        origin,
        target,
        duration=1.5,
        direction="shortest"
    ):

        return self.create_turn(
            self.heading_to_target(origin, target),
            duration,
            direction
        )

    def evaluate(self):

        return {
            "heading_degrees": self.heading,
            "heading_radians": math.radians(
                self.heading
            ),
            "forward": self.forward(),
            "right": self.right(),
            "up": (0.0, 0.0, 1.0)
        }

    def statistics(self):

        return {
            "heading": self.heading,
            "world_space_heading": True,
            "target_facing": True,
            "local_world_conversion": True,
            "shortest_path_turning": True,
            "turning_engine_compatible": True
        }

import math


class ArmRestGeometryEngine:

    @staticmethod
    def solve(
        upper_angle,
        forearm_angle,
        shoulder_spread,
        elbow_bend,
        side
    ):

        if side not in ("Left", "Right"):
            raise ValueError("Invalid arm side")

        values = (
            upper_angle,
            forearm_angle,
            shoulder_spread,
            elbow_bend
        )

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Invalid arm geometry")

        sign = -1 if side == "Left" else 1

        shoulder_correction = (
            upper_angle - shoulder_spread
        )

        elbow_correction = (
            elbow_bend
            - upper_angle
            - forearm_angle
        )

        return {
            "shoulder_y": math.radians(
                sign * shoulder_correction
            ),
            "elbow_y": math.radians(
                sign * elbow_correction
            ),
            "target_shoulder_spread": shoulder_spread,
            "target_elbow_bend": elbow_bend
        }

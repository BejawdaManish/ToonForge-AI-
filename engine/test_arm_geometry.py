import math
import unittest

from collections import Counter

from arm_geometry_engine import (
    ARM_PROFILES,
    build_arm_geometry,
)


class ArmGeometryTests(unittest.TestCase):

    def test_profile_count(self):
        self.assertEqual(len(ARM_PROFILES), 2)

    def test_upper_arm(self):
        vertices, faces = build_arm_geometry(
            "upper_arm"
        )
        self.assertEqual(len(vertices), 320)
        self.assertEqual(len(faces), 290)

    def test_forearm(self):
        vertices, faces = build_arm_geometry(
            "forearm"
        )
        self.assertEqual(len(vertices), 320)
        self.assertEqual(len(faces), 290)

    def test_closed_topology(self):

        for name in ARM_PROFILES:

            _, faces = build_arm_geometry(name)

            edges = Counter()

            for face in faces:
                for i in range(len(face)):
                    edge = tuple(sorted((
                        face[i],
                        face[(i + 1) % len(face)]
                    )))
                    edges[edge] += 1

            self.assertTrue(
                all(v == 2 for v in edges.values())
            )

    def test_finite_vertices(self):

        for name in ARM_PROFILES:

            vertices, _ = build_arm_geometry(name)

            self.assertTrue(all(
                math.isfinite(value)
                for vertex in vertices
                for value in vertex
            ))

    def test_valid_indices(self):

        vertices, faces = build_arm_geometry(
            "forearm"
        )

        self.assertTrue(all(
            0 <= index < len(vertices)
            for face in faces
            for index in face
        ))

    def test_length(self):

        vertices, _ = build_arm_geometry(
            "upper_arm", length=0.75
        )

        self.assertAlmostEqual(
            max(v[2] for v in vertices), 0.75
        )

    def test_thickness(self):

        normal, _ = build_arm_geometry(
            "upper_arm"
        )

        athletic, _ = build_arm_geometry(
            "upper_arm", thickness=1.15
        )

        self.assertGreater(
            max(v[0] for v in athletic),
            max(v[0] for v in normal)
        )

    def test_forearm_taper(self):

        rings = ARM_PROFILES["forearm"]

        self.assertLess(
            rings[-2][1], rings[3][1]
        )

    def test_custom_segments(self):

        vertices, _ = build_arm_geometry(
            "upper_arm", segments=48
        )

        self.assertEqual(len(vertices), 480)

    def test_invalid_segment_type(self):

        with self.assertRaises(ValueError):
            build_arm_geometry("invalid")

    def test_invalid_length(self):

        with self.assertRaises(ValueError):
            build_arm_geometry(
                "upper_arm", length=-1
            )

    def test_invalid_radius(self):

        with self.assertRaises(ValueError):
            build_arm_geometry(
                "forearm", radius=0
            )

    def test_invalid_segments(self):

        with self.assertRaises(ValueError):
            build_arm_geometry(
                "forearm", segments=8
            )

    def test_deterministic_geometry(self):

        self.assertEqual(
            build_arm_geometry("forearm"),
            build_arm_geometry("forearm")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

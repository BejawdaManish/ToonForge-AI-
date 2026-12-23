import math
import unittest
from collections import Counter

from body_profile_engine import (
    BODY_PROFILES,
    get_body_profile,
)

from torso_geometry_engine import (
    TORSO_RINGS,
    build_torso_geometry,
)


class TorsoGeometryTests(unittest.TestCase):

    def setUp(self):
        self.profile = get_body_profile("balanced")

    def test_vertex_count(self):
        vertices, _ = build_torso_geometry(self.profile)
        self.assertEqual(len(vertices), 528)

    def test_face_count(self):
        _, faces = build_torso_geometry(self.profile)
        self.assertEqual(len(faces), 482)

    def test_all_profiles(self):
        for profile in BODY_PROFILES.values():
            vertices, faces = build_torso_geometry(profile)
            self.assertTrue(vertices)
            self.assertTrue(faces)

    def test_finite_vertices(self):
        vertices, _ = build_torso_geometry(self.profile)

        for vertex in vertices:
            self.assertTrue(
                all(math.isfinite(v) for v in vertex)
            )

    def test_valid_face_indices(self):
        vertices, faces = build_torso_geometry(self.profile)

        for face in faces:
            for index in face:
                self.assertTrue(0 <= index < len(vertices))

    def test_closed_mesh(self):
        _, faces = build_torso_geometry(self.profile)

        edges = Counter()

        for face in faces:
            for i in range(len(face)):
                edge = tuple(sorted((
                    face[i],
                    face[(i + 1) % len(face)]
                )))
                edges[edge] += 1

        self.assertTrue(
            all(count == 2 for count in edges.values())
        )

    def test_vertical_bounds(self):
        vertices, _ = build_torso_geometry(self.profile)

        self.assertAlmostEqual(
            min(v[2] for v in vertices), 1.34
        )

        self.assertAlmostEqual(
            max(v[2] for v in vertices), 2.48
        )

    def test_athletic_shoulders(self):
        athletic, _ = build_torso_geometry(
            get_body_profile("athletic")
        )

        slim, _ = build_torso_geometry(
            get_body_profile("slim")
        )

        self.assertGreater(
            max(v[0] for v in athletic),
            max(v[0] for v in slim)
        )

    def test_custom_segments(self):
        vertices, _ = build_torso_geometry(
            self.profile, segments=32
        )

        self.assertEqual(
            len(vertices), len(TORSO_RINGS) * 32
        )

    def test_invalid_segments(self):
        with self.assertRaises(ValueError):
            build_torso_geometry(
                self.profile, segments=8
            )

    def test_deterministic_geometry(self):
        self.assertEqual(
            build_torso_geometry(self.profile),
            build_torso_geometry(self.profile)
        )

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            build_torso_geometry({})


if __name__ == "__main__":
    unittest.main(verbosity=2)

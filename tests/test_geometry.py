import unittest

from nullmouse.geometry import cosine, distance, projection


class GeometryTests(unittest.TestCase):
    def test_distance(self) -> None:
        self.assertEqual(distance((0.0, 0.0), (3.0, 4.0)), 5.0)

    def test_projection(self) -> None:
        self.assertAlmostEqual(projection((0.0, 0.5), (0.0, 0.0), (0.0, 1.0)), 0.5)

    def test_opposite_vectors(self) -> None:
        self.assertAlmostEqual(cosine((0.0, 1.0), (0.0, -2.0)), -1.0)


if __name__ == "__main__":
    unittest.main()

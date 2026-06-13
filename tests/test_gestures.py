import unittest

from nullmouse.config import GestureConfig
from nullmouse.gestures import GestureEngine, Mode


def hand_points(*, open_hand: bool = False, click_pose: bool = False) -> list[tuple[float, float]]:
    points = [(0.50, 0.85)] * 21
    points[0] = (0.50, 0.85)
    points[1:5] = [(0.42, 0.74), (0.35, 0.66), (0.30, 0.57), (0.25, 0.49)]
    points[5:9] = [(0.44, 0.65), (0.44, 0.50), (0.44, 0.35), (0.44, 0.20)]
    points[9:13] = [(0.50, 0.66), (0.50, 0.51), (0.50, 0.36), (0.50, 0.21)]
    points[13:17] = [(0.57, 0.68), (0.57, 0.57), (0.57, 0.55), (0.57, 0.67)]
    points[17:21] = [(0.64, 0.70), (0.64, 0.60), (0.64, 0.59), (0.64, 0.69)]

    if open_hand:
        points[13:17] = [(0.57, 0.68), (0.57, 0.53), (0.57, 0.38), (0.57, 0.23)]
        points[17:21] = [(0.64, 0.70), (0.64, 0.55), (0.64, 0.40), (0.64, 0.25)]

    if click_pose:
        points[12] = (0.60, 0.21)
        points[4] = (0.60, 0.21)

    return points


class GestureEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = GestureConfig()
        self.engine = GestureEngine(self.config)

    def test_open_hand_does_not_start_scroll(self) -> None:
        result = self.engine.update(hand_points(open_hand=True), 10.0)
        self.assertEqual(result.mode, Mode.POINTER)
        self.assertFalse(result.scroll_candidate)

    def test_joined_fingers_enable_scroll_after_hold(self) -> None:
        points = hand_points()
        first = self.engine.update(points, 10.0)
        active = self.engine.update(points, 10.0 + self.config.scroll_activate_seconds + 0.01)
        self.assertTrue(first.scroll_candidate)
        self.assertEqual(active.mode, Mode.SCROLL)
        self.assertIsNotNone(active.scroll_anchor_ratio)

    def test_scroll_is_relative_to_index_second_joint(self) -> None:
        points = hand_points()
        self.engine.update(points, 10.0)
        self.engine.update(points, 10.2)
        moved = hand_points()
        moved[12] = (0.50, 0.17)
        result = self.engine.update(moved, 10.3)
        self.assertEqual(result.mode, Mode.SCROLL)
        self.assertGreater(result.scroll_amount, 0)

    def test_middle_below_joint_exits_scroll(self) -> None:
        points = hand_points()
        self.engine.update(points, 10.0)
        self.engine.update(points, 10.2)
        points[12] = (0.50, 0.60)
        result = self.engine.update(points, 10.3)
        self.assertEqual(result.mode, Mode.POINTER)

    def test_click_requires_stable_hold(self) -> None:
        points = hand_points(click_pose=True)
        first = self.engine.update(points, 10.0)
        clicked = self.engine.update(points, 10.0 + self.config.click_hold_seconds + 0.01)
        held = self.engine.update(points, 10.5)
        self.assertFalse(first.click)
        self.assertTrue(clicked.click)
        self.assertFalse(held.click)


if __name__ == "__main__":
    unittest.main()

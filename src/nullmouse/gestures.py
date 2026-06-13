from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from .config import GestureConfig
from .geometry import Landmarks, cosine, distance, finger_extended, hand_scale, projection, vector


class Mode(Enum):
    POINTER = auto()
    SCROLL = auto()


@dataclass(frozen=True, slots=True)
class GestureResult:
    mode: Mode = Mode.POINTER
    click: bool = False
    scroll_amount: int = 0
    scroll_candidate: bool = False
    scroll_anchor_ratio: float | None = None


class GestureEngine:
    """Turns landmarks into mutually exclusive pointer, click and scroll actions."""

    def __init__(self, config: GestureConfig) -> None:
        self.config = config
        self._scroll_active = False
        self._scroll_candidate_since: float | None = None
        self._scroll_last_seen = 0.0
        self._scroll_anchor_ratio: float | None = None
        self._last_scroll_at = 0.0
        self._click_armed = True
        self._click_candidate_since: float | None = None
        self._last_click_at = 0.0
        self._click_suppressed_until = 0.0

    def reset(self) -> None:
        self._scroll_active = False
        self._scroll_candidate_since = None
        self._scroll_last_seen = 0.0
        self._scroll_anchor_ratio = None
        self._click_candidate_since = None
        self._click_armed = True

    def update(self, points: Landmarks | None, now: float) -> GestureResult:
        if points is None or len(points) < 21:
            self.reset()
            return GestureResult()

        scale = hand_scale(points)
        open_hand = self._is_open_hand(points)
        hard_scroll_exit = open_hand or self._middle_below_index_joint(points)
        scroll_pose = False if hard_scroll_exit else self._is_scroll_pose(points)

        if self._scroll_active:
            if hard_scroll_exit:
                self._leave_scroll(now)
            elif scroll_pose:
                self._scroll_last_seen = now
            elif now - self._scroll_last_seen >= self.config.scroll_release_seconds:
                self._leave_scroll(now)
        elif scroll_pose:
            if self._scroll_candidate_since is None:
                self._scroll_candidate_since = now
            if now - self._scroll_candidate_since >= self.config.scroll_activate_seconds:
                self._enter_scroll(points, scale, now)
        else:
            self._scroll_candidate_since = None

        if self._scroll_active:
            self._click_candidate_since = None
            self._click_armed = False
            amount = self._scroll_amount(points, scale, now)
            return GestureResult(
                mode=Mode.SCROLL,
                scroll_amount=amount,
                scroll_anchor_ratio=self._scroll_anchor_ratio,
            )

        candidate = self._scroll_candidate_since is not None
        click = self._update_click(points, scale, now, blocked=candidate or open_hand)
        return GestureResult(click=click, scroll_candidate=candidate)

    def _enter_scroll(self, points: Landmarks, scale: float, now: float) -> None:
        self._scroll_active = True
        self._scroll_candidate_since = None
        self._scroll_last_seen = now
        self._last_scroll_at = now
        self._scroll_anchor_ratio = (points[12][1] - points[6][1]) / scale

    def _leave_scroll(self, now: float) -> None:
        self._scroll_active = False
        self._scroll_candidate_since = None
        self._scroll_anchor_ratio = None
        self._click_candidate_since = None
        self._click_armed = True
        self._click_suppressed_until = now + self.config.click_after_scroll_delay

    def _scroll_amount(self, points: Landmarks, scale: float, now: float) -> int:
        if self._scroll_anchor_ratio is None:
            return 0
        if now - self._last_scroll_at < self.config.scroll_interval_seconds:
            return 0

        current_ratio = (points[12][1] - points[6][1]) / scale
        delta = self._scroll_anchor_ratio - current_ratio
        if abs(delta) < self.config.scroll_deadzone_ratio:
            return 0

        self._last_scroll_at = now
        amount = round(delta * self.config.scroll_speed)
        return max(-self.config.scroll_max_step, min(self.config.scroll_max_step, amount))

    def _update_click(self, points: Landmarks, scale: float, now: float, blocked: bool) -> bool:
        ratio = distance(points[4], points[12]) / scale

        if ratio > self.config.click_release_ratio:
            self._click_armed = True

        if blocked or now < self._click_suppressed_until:
            self._click_candidate_since = None
            return False

        if not self._click_armed:
            return False

        if ratio >= self.config.click_close_ratio:
            self._click_candidate_since = None
            return False

        if self._click_candidate_since is None:
            self._click_candidate_since = now
            return False

        held_long_enough = now - self._click_candidate_since >= self.config.click_hold_seconds
        cooled_down = now - self._last_click_at >= self.config.click_cooldown_seconds
        if not held_long_enough or not cooled_down:
            return False

        self._last_click_at = now
        self._click_candidate_since = None
        self._click_armed = False
        return True

    def _is_scroll_pose(self, points: Landmarks) -> bool:
        scale = hand_scale(points)
        threshold = (
            self.config.scroll_join_exit_ratio
            if self._scroll_active
            else self.config.scroll_join_ratio
        )
        index_extended = finger_extended(points, 5, 6, 8)
        middle_extended = finger_extended(points, 9, 10, 12)
        ring_extended = finger_extended(points, 13, 14, 16)
        pinky_extended = finger_extended(points, 17, 18, 20)
        fingers_joined = distance(points[8], points[12]) < scale * threshold
        joints_joined = distance(points[7], points[11]) < scale * (threshold + 0.12)
        parallel = cosine(vector(points[5], points[8]), vector(points[9], points[12])) > self.config.scroll_parallel_cosine
        open_hand = ring_extended and pinky_extended

        if self._scroll_active:
            return index_extended and middle_extended and fingers_joined and not open_hand
        return (
            index_extended
            and middle_extended
            and fingers_joined
            and joints_joined
            and parallel
            and not open_hand
        )

    @staticmethod
    def _is_open_hand(points: Landmarks) -> bool:
        return all(
            (
                finger_extended(points, 5, 6, 8),
                finger_extended(points, 9, 10, 12),
                finger_extended(points, 13, 14, 16),
                finger_extended(points, 17, 18, 20),
            )
        )

    def _middle_below_index_joint(self, points: Landmarks) -> bool:
        joint_position = projection(points[6], points[5], points[8])
        middle_position = projection(points[12], points[5], points[8])
        return middle_position < joint_position - self.config.middle_below_joint_tolerance

from __future__ import annotations

import math

import pyautogui

from .config import PointerConfig
from .geometry import Point


class MouseController:
    def __init__(self, config: PointerConfig) -> None:
        self.config = config
        self.sensitivity = config.sensitivity
        self._screen_width, self._screen_height = pyautogui.size()
        self._filtered: Point | None = None
        pyautogui.PAUSE = 0
        pyautogui.MINIMUM_DURATION = 0

    def move(self, normalized_index_tip: Point) -> None:
        target = self._map_to_screen(normalized_index_tip)
        if self._filtered is None:
            self._filtered = target
        else:
            distance_to_target = math.dist(self._filtered, target)
            if distance_to_target < self.config.deadzone:
                return
            alpha = self.config.fast_alpha if distance_to_target > self.config.fast_distance else self.config.slow_alpha
            self._filtered = (
                self._filtered[0] + (target[0] - self._filtered[0]) * alpha,
                self._filtered[1] + (target[1] - self._filtered[1]) * alpha,
            )
        self._safe_move(*self._filtered)

    def click(self) -> None:
        try:
            pyautogui.click(_pause=False)
        except pyautogui.FailSafeException:
            pass

    def scroll(self, amount: int) -> None:
        if amount == 0:
            return
        try:
            pyautogui.scroll(amount, _pause=False)
        except pyautogui.FailSafeException:
            pass

    def adjust_sensitivity(self, direction: int) -> None:
        value = self.sensitivity + direction * self.config.sensitivity_step
        self.sensitivity = max(self.config.minimum_sensitivity, min(self.config.maximum_sensitivity, value))

    def control_area(self) -> tuple[float, float, float, float]:
        width = 1 / self.sensitivity
        height = 1 / self.sensitivity
        left = (1 - width) / 2
        top = (1 - height) / 2
        return left, top, left + width, top + height

    def _map_to_screen(self, point: Point) -> Point:
        left, top, right, bottom = self.control_area()
        normalized_x = min(1.0, max(0.0, (point[0] - left) / (right - left)))
        normalized_y = min(1.0, max(0.0, (point[1] - top) / (bottom - top)))
        margin = self.config.screen_margin
        return (
            margin + normalized_x * (self._screen_width - 1 - margin * 2),
            margin + normalized_y * (self._screen_height - 1 - margin * 2),
        )

    @staticmethod
    def _safe_move(x: float, y: float) -> None:
        try:
            pyautogui.moveTo(x, y, duration=0, _pause=False)
        except pyautogui.FailSafeException:
            pass

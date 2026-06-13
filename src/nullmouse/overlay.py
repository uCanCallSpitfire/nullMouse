from __future__ import annotations

import cv2
import numpy as np

from .geometry import Landmarks, hand_scale
from .gestures import GestureResult, Mode

CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
)

BONE = (240, 245, 255)
BONE_SHADOW = (45, 70, 95)
JOINT = (255, 255, 255)
TIP = (0, 220, 255)
POINTER = (255, 205, 70)
SCROLL = (255, 80, 220)
TEXT = (225, 255, 240)


def draw(
    frame: np.ndarray,
    points: Landmarks | None,
    result: GestureResult,
    control_area: tuple[float, float, float, float],
    fps: float,
    sensitivity: float,
) -> None:
    if points is not None:
        pixels = _pixels(frame, points)
        _draw_hand(frame, pixels)
        if result.mode is Mode.SCROLL:
            _draw_scroll_lock(frame, points, pixels, result.scroll_anchor_ratio)
        else:
            _draw_pointer(frame, pixels[8], control_area)

    mode = "SCROLL LOCK" if result.mode is Mode.SCROLL else "POINTER"
    status = f"{fps:.0f} FPS  |  {mode}  |  sensitivity {sensitivity:.2f}"
    cv2.putText(frame, status, (12, frame.shape[0] - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.58, TEXT, 2, cv2.LINE_AA)
    cv2.putText(frame, "Index: move   Thumb+middle: click   Index+middle: scroll", (12, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.57, TEXT, 2, cv2.LINE_AA)
    cv2.putText(frame, "+/- sensitivity   Q or double Esc: exit", (12, 51), cv2.FONT_HERSHEY_SIMPLEX, 0.52, TEXT, 1, cv2.LINE_AA)


def _pixels(frame: np.ndarray, points: Landmarks) -> tuple[tuple[int, int], ...]:
    height, width = frame.shape[:2]
    return tuple((round(x * width), round(y * height)) for x, y in points)


def _draw_hand(frame: np.ndarray, pixels: tuple[tuple[int, int], ...]) -> None:
    for start, end in CONNECTIONS:
        cv2.line(frame, pixels[start], pixels[end], BONE_SHADOW, 5, cv2.LINE_AA)
        cv2.line(frame, pixels[start], pixels[end], BONE, 2, cv2.LINE_AA)
    for index, point in enumerate(pixels):
        radius = 6 if index in {4, 8, 12, 16, 20} else 4
        color = TIP if radius == 6 else JOINT
        cv2.circle(frame, point, radius + 3, BONE_SHADOW, -1, cv2.LINE_AA)
        cv2.circle(frame, point, radius, color, -1, cv2.LINE_AA)


def _draw_pointer(frame: np.ndarray, index_tip: tuple[int, int], area: tuple[float, float, float, float]) -> None:
    height, width = frame.shape[:2]
    left, top, right, bottom = area
    cv2.rectangle(
        frame,
        (round(left * width), round(top * height)),
        (round(right * width), round(bottom * height)),
        POINTER,
        2,
        cv2.LINE_AA,
    )
    cv2.circle(frame, index_tip, 11, POINTER, 2, cv2.LINE_AA)


def _draw_scroll_lock(
    frame: np.ndarray,
    points: Landmarks,
    pixels: tuple[tuple[int, int], ...],
    anchor_ratio: float | None,
) -> None:
    if anchor_ratio is None:
        return
    height, width = frame.shape[:2]
    scale_pixels = hand_scale(points) * height
    joint_x, joint_y = pixels[6]
    line_y = round(joint_y + anchor_ratio * scale_pixels)
    left = max(0, joint_x - 125)
    right = min(width - 1, joint_x + 125)
    cv2.line(frame, (left, line_y), (right, line_y), SCROLL, 2, cv2.LINE_AA)
    cv2.circle(frame, pixels[6], 10, SCROLL, 2, cv2.LINE_AA)
    cv2.line(frame, pixels[12], (pixels[12][0], line_y), SCROLL, 1, cv2.LINE_AA)
    cv2.putText(frame, "SCROLL LOCK", (right + 8 if right + 120 < width else left, max(22, line_y - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, SCROLL, 2, cv2.LINE_AA)

from __future__ import annotations

import math
from collections.abc import Sequence

Point = tuple[float, float]
Landmarks = Sequence[Point]


def distance(first: Point, second: Point) -> float:
    return math.hypot(first[0] - second[0], first[1] - second[1])


def vector(start: Point, end: Point) -> Point:
    return end[0] - start[0], end[1] - start[1]


def length(value: Point) -> float:
    return math.hypot(value[0], value[1])


def cosine(first: Point, second: Point) -> float:
    denominator = length(first) * length(second)
    if denominator == 0:
        return 1.0
    return (first[0] * second[0] + first[1] * second[1]) / denominator


def projection(point: Point, axis_start: Point, axis_end: Point) -> float:
    axis = vector(axis_start, axis_end)
    axis_length_squared = axis[0] ** 2 + axis[1] ** 2
    if axis_length_squared == 0:
        return 0.0
    offset = vector(axis_start, point)
    return (offset[0] * axis[0] + offset[1] * axis[1]) / axis_length_squared


def hand_scale(points: Landmarks) -> float:
    palm_width = distance(points[5], points[17])
    palm_height = distance(points[0], points[9])
    return max(0.04, palm_width, palm_height)


def finger_extended(points: Landmarks, mcp: int, pip: int, tip: int) -> bool:
    scale = hand_scale(points)
    direction = vector(points[mcp], points[pip])
    return (
        projection(points[tip], points[mcp], points[pip]) > 1.30
        and distance(points[mcp], points[tip]) > scale * 0.68
        and cosine(vector(points[pip], points[mcp]), vector(points[pip], points[tip])) < -0.20
        and length(direction) > 0
    )

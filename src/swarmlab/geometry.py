"""Basic geometry. Convention: angles in radians, counter-clockwise positive, 0 = +x axis."""

from __future__ import annotations

import math
from dataclasses import dataclass


def wrap_angle(a: float) -> float:
    """Wrap an angle to (-pi, pi]."""
    w = math.remainder(a, 2.0 * math.pi)  # in [-pi, pi]
    return math.pi if w == -math.pi else w


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    theta: float  # heading, radians


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle obstacle."""

    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def distance_to(self, x: float, y: float) -> float:
        """Euclidean distance from a point to the rectangle (0 if inside)."""
        dx = max(self.x_min - x, 0.0, x - self.x_max)
        dy = max(self.y_min - y, 0.0, y - self.y_max)
        return math.hypot(dx, dy)

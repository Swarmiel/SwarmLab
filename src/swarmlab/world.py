"""GROUND TRUTH: the static world. Only the simulator and evaluation code may read this.

Strategies/controllers must never import this module (enforced by tests/test_information.py).
"""

from __future__ import annotations

from dataclasses import dataclass

from .geometry import Rect


@dataclass(frozen=True)
class World:
    width: float
    height: float
    obstacles: tuple[Rect, ...] = ()

    def is_free(self, x: float, y: float, radius: float) -> bool:
        """True if a disk of `radius` centred at (x, y) is inside bounds and touches no obstacle."""
        if not (radius <= x <= self.width - radius and radius <= y <= self.height - radius):
            return False
        return all(o.distance_to(x, y) >= radius for o in self.obstacles)

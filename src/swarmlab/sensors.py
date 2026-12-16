"""OBSERVATIONS: the imperfect information a robot may receive.

`Observation` is the only thing the simulator hands to a controller. It deliberately carries no
reference to the true state or the world.

Current sensor: a noisy absolute pose reading (think: external camera). Noise is i.i.d. Gaussian
per reading. No bias, drift, dropout or correlation yet.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .geometry import Pose, wrap_angle


@dataclass(frozen=True)
class Observation:
    x: float
    y: float
    theta: float


@dataclass(frozen=True)
class PoseSensor:
    position_std: float = 0.0
    heading_std_rad: float = 0.0

    def observe(self, truth: Pose, rng: np.random.Generator) -> Observation:
        zx, zy, zt = rng.standard_normal(3)  # always 3 draws: aligned streams
        return Observation(
            x=truth.x + zx * self.position_std,
            y=truth.y + zy * self.position_std,
            theta=wrap_angle(truth.theta + zt * self.heading_std_rad),
        )

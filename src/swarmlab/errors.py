"""Motion error model: how the *executed* motion deviates from the *commanded* motion.

Taxonomy (kept distinct on purpose):
  - systematic bias : same deviation every time (scale / offset). Deterministic given the command.
  - stochastic noise: zero-mean random deviation, independent per command.
  (Drift and component failure are NOT modelled yet; they need state that persists across steps.)

Every command always consumes exactly one random draw, even when the noise std is 0. This keeps
the random stream aligned across scenarios so that comparing error models with the same seed
changes *only* the error model (common random numbers).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class MotionErrorModel:
    dist_scale_bias: float = 0.0  # systematic: executed = commanded * (1 + b)
    dist_noise_rel: float = 0.0  # stochastic: std = rel * |commanded distance|
    turn_offset_rad: float = 0.0  # systematic: added to every turn
    turn_scale_bias: float = 0.0  # systematic: executed = commanded * (1 + b) + offset
    turn_noise_std_rad: float = 0.0  # stochastic: absolute std per turn

    def actual_distance(self, commanded: float, rng: np.random.Generator) -> float:
        z = rng.standard_normal()
        return commanded * (1.0 + self.dist_scale_bias) + z * self.dist_noise_rel * abs(commanded)

    def actual_turn(self, commanded: float, rng: np.random.Generator) -> float:
        z = rng.standard_normal()
        return (
            commanded * (1.0 + self.turn_scale_bias)
            + self.turn_offset_rad
            + z * self.turn_noise_std_rad
        )

"""EVALUATION: compares ground truth with expectation. Uses truth, so it lives outside strategies.

Endpoint error is measured against the *expected* final pose (error-free execution of the same
commands). Signed components are kept because the sign of a mean error distinguishes systematic
bias (mean != 0) from pure noise (mean ~ 0, spread > 0).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .geometry import wrap_angle
from .scenario import Scenario
from .sim import Trace


@dataclass(frozen=True)
class EndpointError:
    dx: float  # actual - expected, metres
    dy: float
    dtheta: float  # wrapped to (-pi, pi], radians
    position_error: float  # hypot(dx, dy)
    collisions: int


def endpoint_error(tr: Trace) -> EndpointError:
    a, e = tr.actual[-1], tr.expected[-1]
    dx, dy = a.x - e.x, a.y - e.y
    return EndpointError(dx, dy, wrap_angle(a.theta - e.theta), math.hypot(dx, dy), tr.collisions)


def run_many(scenario: Scenario, n: int, base_seed: int | None = None) -> list[Trace]:
    """n independent runs with seeds base_seed, base_seed+1, ... (same seeds => same runs)."""
    s0 = scenario.seed if base_seed is None else base_seed
    return [scenario.simulator.run(scenario.make_controller(), seed=s0 + i) for i in range(n)]


def summarize(values: np.ndarray) -> dict[str, float]:
    """Mean with a normal-approximation 95% CI (reasonable for n >~ 30), plus spread."""
    n = len(values)
    mean = float(np.mean(values))
    std = float(np.std(values, ddof=1)) if n > 1 else float("nan")
    half = 1.96 * std / math.sqrt(n) if n > 1 else float("nan")
    return {
        "n": n,
        "mean": mean,
        "std": std,
        "ci95_low": mean - half,
        "ci95_high": mean + half,
        "median": float(np.median(values)),
        "p95": float(np.percentile(values, 95)),
    }

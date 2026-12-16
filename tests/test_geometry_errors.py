import math

import numpy as np
from hypothesis import given
from hypothesis import strategies as st

from swarmlab.errors import MotionErrorModel
from swarmlab.geometry import Rect, wrap_angle


@given(st.floats(-1e6, 1e6))
def test_wrap_angle_range_and_equivalence(a):
    w = wrap_angle(a)
    assert -math.pi < w <= math.pi
    assert math.isclose(math.cos(w), math.cos(a), abs_tol=1e-6)
    assert math.isclose(math.sin(w), math.sin(a), abs_tol=1e-6)


def test_rect_distance():
    r = Rect(0, 0, 2, 1)
    assert r.distance_to(1, 0.5) == 0.0
    assert r.distance_to(5, 0.5) == 3.0
    assert math.isclose(r.distance_to(5, 5), math.hypot(3, 4))


def test_zero_error_model_is_identity():
    m, rng = MotionErrorModel(), np.random.default_rng(0)
    assert m.actual_distance(3.0, rng) == 3.0
    assert m.actual_turn(1.0, rng) == 1.0


@given(st.floats(-10, 10), st.floats(-0.5, 0.5))
def test_systematic_bias_is_deterministic(d, b):
    m = MotionErrorModel(dist_scale_bias=b)
    r1, r2 = np.random.default_rng(1), np.random.default_rng(2)
    assert m.actual_distance(d, r1) == m.actual_distance(d, r2) == d * (1 + b)


def test_noise_std_does_not_shift_random_stream():
    """Common random numbers: std=0 and std>0 models consume the stream identically."""
    r0, r1 = np.random.default_rng(7), np.random.default_rng(7)
    MotionErrorModel().actual_turn(1.0, r0)
    MotionErrorModel(turn_noise_std_rad=0.3).actual_turn(1.0, r1)
    assert r0.standard_normal() == r1.standard_normal()


def test_noise_is_zero_mean_with_requested_std():
    m, rng = MotionErrorModel(turn_noise_std_rad=0.1), np.random.default_rng(0)
    x = np.array([m.actual_turn(0.0, rng) for _ in range(20_000)])
    assert abs(x.mean()) < 0.01 and abs(x.std() - 0.1) < 0.01

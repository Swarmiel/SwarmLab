"""Integration tests for the browser UI: API contract, replay fidelity, page independence."""

import math
import re

from hypothesis import given, settings
from hypothesis import strategies as st

from swarmlab.controllers import open_loop_square
from swarmlab.explore import PAGE_PATH, PARAMS, _clean, _simulator, compute
from swarmlab.geometry import wrap_angle
from swarmlab.metrics import endpoint_error

HTML = PAGE_PATH.read_text(encoding="utf-8")
NOISY = {
    "dist_scale_bias_pct": ["3"],
    "dist_noise_pct": ["4"],
    "turn_offset_deg": ["2"],
    "turn_noise_deg": ["3"],
    "seed": ["11"],
    "n": ["40"],
}


# --- the page and the API agree on the experimental controls ---------------------------------


def test_page_controls_match_python_params():
    rows = re.findall(r"\['(\w+)','[^']*',(-?[\d.]+),(-?[\d.]+),(-?[\d.]+),[\d.]+,'[^']*'\]", HTML)
    page = {k: (float(d), float(lo), float(hi)) for k, d, lo, hi in rows}
    assert page == {k: tuple(map(float, v)) for k, v in PARAMS.items()}


def test_page_is_static_drawing_code_only():
    assert "Math.random" not in HTML  # no simulation randomness in the browser
    assert not re.search(r"(src|href)\s*=\s*[\"']https?://", HTML)  # no CDN / external assets
    assert "react" not in HTML.lower() and "<script src" not in HTML
    assert re.findall(r"fetch\(['\"`]([^'\"`?]+)", HTML) == ["/api/run"]


# --- recorded states: replay data is exactly what the simulator recorded ---------------------


def test_actual_and_expected_poses_equal_the_recorded_trace_exactly():
    r = compute(NOISY, aggregate=False)
    p = _clean(NOISY)
    tr = _simulator(p).run(open_loop_square(p["side"]), seed=int(p["seed"]))
    assert r["actual_poses"] == [[q.x, q.y, q.theta] for q in tr.actual]
    assert r["expected_poses"] == [[q.x, q.y, q.theta] for q in tr.expected]
    # legacy XY arrays are the same states, rounded
    assert r["actual"] == [[round(x, 5), round(y, 5)] for x, y, _ in r["actual_poses"]]
    assert r["expected"] == [[round(x, 5), round(y, 5)] for x, y, _ in r["expected_poses"]]


def test_expected_poses_match_independent_kinematics():
    side = 4.0
    r = compute({"side": [str(side)], "turn_offset_deg": ["5"]}, False)
    x, y, th = 2.0, 2.0, 0.0
    ref = [[x, y, th]]
    for _ in range(4):
        x, y = x + side * math.cos(th), y + side * math.sin(th)
        ref.append([x, y, th])
        th = wrap_angle(th + math.pi / 2)
        ref.append([x, y, th])
    assert len(r["expected_poses"]) == len(ref) == 9
    for got, want in zip(r["expected_poses"], ref, strict=True):
        assert all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(got, want, strict=True))


def test_each_replay_segment_is_a_pure_move_or_pure_turn():
    """Interpolation between boundaries is therefore a straight line (move) or an in-place
    rotation (turn), which is what the simulator does; nothing else is being invented."""
    r = compute(NOISY, aggregate=False)
    for poses in (r["actual_poses"], r["expected_poses"]):
        for i, (a, b) in enumerate(zip(poses, poses[1:], strict=False)):
            if i % 2 == 0:  # Move: heading unchanged, displacement along the heading
                assert b[2] == a[2]
                dx, dy = b[0] - a[0], b[1] - a[1]
                assert abs(dx * math.sin(a[2]) - dy * math.cos(a[2])) < 1e-9
            else:  # Turn: position unchanged
                assert (b[0], b[1]) == (a[0], a[1])


def test_start_pose_and_world_description_come_from_the_simulator():
    r = compute({}, aggregate=False)
    assert r["actual_poses"][0] == r["expected_poses"][0] == [2.0, 2.0, 0.0]
    assert r["world"] == {"width": 10.0, "height": 10.0, "robot_radius": 0.2, "obstacles": []}


@settings(max_examples=40, deadline=None)
@given(
    st.fixed_dictionaries(
        {
            k: st.floats(lo, hi).map(lambda v: [repr(v)])
            for k, (_, lo, hi) in PARAMS.items()
            if k != "n"
        }
    )
)
def test_poses_are_finite_wrapped_and_complete_for_any_slider_setting(q):
    r = compute({**q, "n": ["10"]}, aggregate=False)
    assert len(r["actual_poses"]) == len(r["expected_poses"]) == 9
    for x, y, th in r["actual_poses"] + r["expected_poses"]:
        assert math.isfinite(x) and math.isfinite(y) and -math.pi < th <= math.pi


# --- Monte Carlo behaviour is unchanged -------------------------------------------------------


def test_aggregate_does_not_change_single_run_and_is_consistent_with_it():
    plain, agg = compute(NOISY, False), compute(NOISY, True)
    for k in ("actual_poses", "expected_poses", "world", "single"):
        assert plain[k] == agg[k]
    # Monte Carlo run 0 uses the same seed as the single run
    assert agg["endpoints"][0] == plain["actual"][-1]
    p = _clean(NOISY)
    sim = _simulator(p)
    dx = [endpoint_error(sim.run(open_loop_square(p["side"]), seed=11 + i)).dx for i in range(40)]
    assert math.isclose(agg["stats"]["dx"]["mean"], sum(dx) / 40, abs_tol=1e-12)

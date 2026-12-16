import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from swarmlab.controllers import Move, OpenLoopPath, Turn, open_loop_square
from swarmlab.errors import MotionErrorModel
from swarmlab.geometry import Pose, Rect
from swarmlab.sensors import PoseSensor
from swarmlab.sim import Simulator
from swarmlab.world import World

OPEN = World(10, 10)


def sim(world=OPEN, **kw):
    return Simulator(world, Pose(2, 2, 0), **kw)


def test_ideal_square_closes():
    tr = sim().run(open_loop_square(4.0), seed=0)
    end, start = tr.actual[-1], tr.actual[0]
    assert math.isclose(end.x, start.x, abs_tol=1e-9) and math.isclose(end.y, start.y, abs_tol=1e-9)
    assert tr.collisions == 0
    assert len(tr.actual) == len(tr.expected) == len(tr.observed) == 9


def test_expected_path_ignores_errors_and_obstacles():
    a = sim().run(open_loop_square(4.0), seed=0).expected
    b = (
        sim(
            world=World(10, 10, (Rect(4, 1, 5, 3),)),
            motion_errors=MotionErrorModel(dist_noise_rel=0.1, turn_noise_std_rad=0.1),
        )
        .run(open_loop_square(4.0), seed=5)
        .expected
    )
    assert a == b


def test_same_seed_same_trace_different_seed_different_trace():
    s = sim(
        motion_errors=MotionErrorModel(dist_noise_rel=0.05, turn_noise_std_rad=0.05),
        sensor=PoseSensor(0.1, 0.1),
    )
    t1, t2, t3 = (s.run(open_loop_square(4.0), seed=k) for k in (3, 3, 4))
    assert t1 == t2
    assert t1.actual != t3.actual


def test_systematic_only_errors_do_not_depend_on_seed():
    s = sim(motion_errors=MotionErrorModel(dist_scale_bias=0.03, turn_offset_rad=0.05))
    assert (
        s.run(open_loop_square(4.0), seed=1).actual == s.run(open_loop_square(4.0), seed=2).actual
    )


def test_sensor_noise_does_not_change_motion_realisation():
    me = MotionErrorModel(dist_noise_rel=0.05, turn_noise_std_rad=0.05)
    a = sim(motion_errors=me).run(open_loop_square(4.0), seed=9).actual
    b = sim(motion_errors=me, sensor=PoseSensor(0.5, 0.5)).run(open_loop_square(4.0), seed=9).actual
    assert a == b


def test_wall_stops_robot_and_counts_collision():
    tr = sim().run(OpenLoopPath([Move(100.0)]), seed=0)
    assert tr.collisions == 1
    assert 9.7 < tr.actual[-1].x <= 9.8  # stopped within one sub-step of the wall (10 - radius)


def test_obstacle_blocks_path():
    tr = sim(world=World(10, 10, (Rect(4, 1, 5, 3),))).run(open_loop_square(4.0), seed=0)
    assert tr.collisions >= 1
    assert tr.actual[1].x < 4.0 - 0.2 + 1e-9


def test_start_inside_obstacle_rejected():
    with pytest.raises(ValueError):
        Simulator(World(10, 10, (Rect(1, 1, 3, 3),)), Pose(2, 2, 0))


cmds = st.lists(
    st.one_of(st.builds(Move, st.floats(-6, 6)), st.builds(Turn, st.floats(-7, 7))), max_size=30
)


@settings(max_examples=100)
@given(cmds, st.integers(0, 2**32 - 1))
def test_robot_never_ends_a_step_inside_an_obstacle_or_outside_bounds(commands, seed):
    world = World(10, 10, (Rect(4, 4, 6, 6), Rect(0, 7, 3, 8)))
    s = Simulator(world, Pose(2, 2, 0), motion_errors=MotionErrorModel(0.05, 0.05, 0.02, 0.0, 0.05))
    tr = s.run(OpenLoopPath(commands), seed=seed)
    assert all(world.is_free(p.x, p.y, s.robot_radius) for p in tr.actual)

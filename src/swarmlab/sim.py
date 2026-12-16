"""The simulator: owns ground truth, applies imperfect motion, emits observations.

Information flow per step (see README):
    truth --sensor--> Observation --controller--> Command --error model + collisions--> new truth

Randomness: one SeedSequence(seed) is split into independent streams for motion and sensing, so
changing sensor noise never changes the motion noise realised for the same seed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .controllers import Command, Controller, Move, Turn
from .errors import MotionErrorModel
from .geometry import Pose, wrap_angle
from .sensors import Observation, PoseSensor
from .world import World


@dataclass
class Trace:
    """Everything recorded in one run. Index i of each list refers to the same instant."""

    expected: list[Pose] = field(default_factory=list)  # error-free execution of the same commands
    actual: list[Pose] = field(default_factory=list)  # ground truth (evaluation use only)
    observed: list[Observation] = field(default_factory=list)  # what the robot could see
    commands: list[Command] = field(default_factory=list)
    collisions: int = 0


def ideal_step(pose: Pose, cmd: Command) -> Pose:
    """Nominal kinematics: what the command *should* do (no errors, no obstacles)."""
    if isinstance(cmd, Move):
        return Pose(
            pose.x + cmd.distance * math.cos(pose.theta),
            pose.y + cmd.distance * math.sin(pose.theta),
            pose.theta,
        )
    return Pose(pose.x, pose.y, wrap_angle(pose.theta + cmd.angle))


@dataclass(frozen=True)
class Simulator:
    world: World
    start: Pose
    robot_radius: float = 0.2
    motion_errors: MotionErrorModel = MotionErrorModel()
    sensor: PoseSensor = PoseSensor()

    def __post_init__(self) -> None:
        if not self.world.is_free(self.start.x, self.start.y, self.robot_radius):
            raise ValueError("start pose is not collision-free")

    def run(self, controller: Controller, seed: int, max_steps: int = 10_000) -> Trace:
        motion_ss, sensor_ss = np.random.SeedSequence(seed).spawn(2)
        motion_rng = np.random.default_rng(motion_ss)
        sensor_rng = np.random.default_rng(sensor_ss)

        truth = self.start
        nominal = self.start
        tr = Trace(expected=[nominal], actual=[truth])
        for _ in range(max_steps):
            obs = self.sensor.observe(truth, sensor_rng)
            tr.observed.append(obs)
            cmd = controller.act(obs)  # the ONLY information the controller receives
            if cmd is None:
                break
            truth, collided = self._execute(truth, cmd, motion_rng)
            nominal = ideal_step(nominal, cmd)
            tr.commands.append(cmd)
            tr.actual.append(truth)
            tr.expected.append(nominal)
            tr.collisions += collided
        else:
            raise RuntimeError(f"controller did not finish within {max_steps} steps")
        return tr

    def _execute(self, pose: Pose, cmd: Command, rng: np.random.Generator) -> tuple[Pose, int]:
        if isinstance(cmd, Turn):
            return Pose(
                pose.x,
                pose.y,
                wrap_angle(pose.theta + self.motion_errors.actual_turn(cmd.angle, rng)),
            ), 0
        dist = self.motion_errors.actual_distance(cmd.distance, rng)
        return self._slide(pose, dist)

    def _slide(self, pose: Pose, distance: float) -> tuple[Pose, int]:
        """Advance along the heading in sub-steps of radius/2 (a disk cannot tunnel through
        an obstacle at this resolution); stop at the last free position on contact."""
        n = max(1, math.ceil(abs(distance) / (self.robot_radius / 2)))
        dx = distance / n * math.cos(pose.theta)
        dy = distance / n * math.sin(pose.theta)
        x, y = pose.x, pose.y
        for _ in range(n):
            if not self.world.is_free(x + dx, y + dy, self.robot_radius):
                return Pose(x, y, pose.theta), 1
            x, y = x + dx, y + dy
        return Pose(x, y, pose.theta), 0

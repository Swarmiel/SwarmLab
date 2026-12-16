"""Scenario = a complete, serialisable experimental condition (TOML file -> objects).

Unknown keys are rejected so that a typo cannot silently fall back to a default.
Angles are written in degrees in files and converted to radians here.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .controllers import Controller, open_loop_square
from .errors import MotionErrorModel
from .geometry import Pose, Rect
from .sensors import PoseSensor
from .sim import Simulator
from .world import World

_ALLOWED = {
    "": {"name", "description", "seed", "world", "robot", "motion_errors", "sensor", "controller"},
    "world": {"width", "height", "obstacles"},
    "robot": {"radius", "start"},
    "motion_errors": {
        "dist_scale_bias",
        "dist_noise_rel",
        "turn_offset_deg",
        "turn_scale_bias",
        "turn_noise_std_deg",
    },
    "sensor": {"position_std", "heading_std_deg"},
    "controller": {"type", "side", "laps"},
}


def _check_keys(section: str, d: dict) -> None:
    extra = set(d) - _ALLOWED[section]
    if extra:
        where = f"[{section}]" if section else "top level"
        raise ValueError(f"unknown key(s) {sorted(extra)} in {where}")


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    seed: int
    simulator: Simulator
    controller_side: float
    controller_laps: int

    def make_controller(self) -> Controller:
        return open_loop_square(self.controller_side, self.controller_laps)


def load_scenario(path: str | Path) -> Scenario:
    path = Path(path)
    with path.open("rb") as f:
        raw = tomllib.load(f)
    _check_keys("", raw)
    for section in ("world", "robot", "motion_errors", "sensor", "controller"):
        _check_keys(section, raw.get(section, {}))

    w, r = raw["world"], raw["robot"]
    me, se, c = raw.get("motion_errors", {}), raw.get("sensor", {}), raw["controller"]
    if c["type"] != "square":
        raise ValueError(f"unknown controller type {c['type']!r} (only 'square' exists so far)")

    deg = math.radians
    sx, sy, sth_deg = r["start"]
    sim = Simulator(
        world=World(w["width"], w["height"], tuple(Rect(*o) for o in w.get("obstacles", []))),
        start=Pose(sx, sy, deg(sth_deg)),
        robot_radius=r.get("radius", 0.2),
        motion_errors=MotionErrorModel(
            dist_scale_bias=me.get("dist_scale_bias", 0.0),
            dist_noise_rel=me.get("dist_noise_rel", 0.0),
            turn_offset_rad=deg(me.get("turn_offset_deg", 0.0)),
            turn_scale_bias=me.get("turn_scale_bias", 0.0),
            turn_noise_std_rad=deg(me.get("turn_noise_std_deg", 0.0)),
        ),
        sensor=PoseSensor(se.get("position_std", 0.0), deg(se.get("heading_std_deg", 0.0))),
    )
    return Scenario(
        name=raw.get("name", path.stem),
        description=raw.get("description", ""),
        seed=raw.get("seed", 0),
        simulator=sim,
        controller_side=c["side"],
        controller_laps=c.get("laps", 1),
    )

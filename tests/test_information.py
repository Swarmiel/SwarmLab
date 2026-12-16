"""Information-architecture tests: strategies must not be able to reach ground truth."""

import ast
import dataclasses
from pathlib import Path

import swarmlab
from swarmlab.controllers import OpenLoopPath, open_loop_square
from swarmlab.geometry import Pose
from swarmlab.sensors import Observation, PoseSensor
from swarmlab.sim import Simulator
from swarmlab.world import World

PKG = Path(swarmlab.__file__).parent
FORBIDDEN_FOR_STRATEGIES = {"world", "sim", "errors", "metrics", "scenario"}
STRATEGY_MODULES = ["controllers.py"]  # add every new strategy module here


def _imported_swarmlab_modules(path: Path) -> set[str]:
    mods = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom):
            if node.level >= 1 and node.module:  # `from .world import ...`
                mods.add(node.module.split(".")[0])
            elif node.level >= 1:  # `from . import world`
                mods.update(a.name for a in node.names)
            elif node.module and node.module.startswith("swarmlab."):
                mods.add(node.module.split(".")[1])
        elif isinstance(node, ast.Import):
            mods.update(a.name.split(".")[1] for a in node.names if a.name.startswith("swarmlab."))
    return mods


def test_strategy_modules_do_not_import_ground_truth_modules():
    for name in STRATEGY_MODULES:
        bad = _imported_swarmlab_modules(PKG / name) & FORBIDDEN_FOR_STRATEGIES
        assert not bad, f"{name} imports ground-truth modules: {bad}"


def test_import_checker_actually_detects_violations(tmp_path):
    p = tmp_path / "evil.py"
    p.write_text("from .world import World\nfrom swarmlab.sim import Simulator\n")
    assert _imported_swarmlab_modules(p) == {"world", "sim"}


def test_controller_receives_only_observations():
    seen = []

    class Spy(OpenLoopPath):
        def act(self, *args, **kwargs):
            seen.append((args, kwargs))
            return super().act(*args, **kwargs)

    sim = Simulator(World(10, 10), Pose(2, 2, 0), sensor=PoseSensor(0.1, 0.1))
    sim.run(Spy(open_loop_square(4.0).__dict__["_commands"]), seed=0)
    assert seen and all(k == {} and len(a) == 1 and type(a[0]) is Observation for a, k in seen)


def test_observation_is_plain_immutable_data_without_references_to_truth():
    assert {f.name for f in dataclasses.fields(Observation)} == {"x", "y", "theta"}
    assert Observation.__dataclass_params__.frozen
    sim = Simulator(World(10, 10), Pose(2, 2, 0))
    obs = sim.sensor.observe(sim.start, __import__("numpy").random.default_rng(0))
    assert all(isinstance(v, float) for v in dataclasses.asdict(obs).values())


def test_observation_is_noisy_when_configured_and_exact_otherwise():
    import numpy as np

    truth = Pose(2, 2, 0.5)
    exact = PoseSensor().observe(truth, np.random.default_rng(0))
    assert (exact.x, exact.y, exact.theta) == (2, 2, 0.5)
    noisy = PoseSensor(0.1, 0.1).observe(truth, np.random.default_rng(0))
    assert (noisy.x, noisy.y, noisy.theta) != (2, 2, 0.5)

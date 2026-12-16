import math

import pytest

from conftest import SCENARIOS
from swarmlab.cli import main
from swarmlab.metrics import endpoint_error, run_many, summarize
from swarmlab.scenario import load_scenario


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda p: p.stem)
def test_every_shipped_scenario_loads_and_runs(path):
    sc = load_scenario(path)
    tr = sc.simulator.run(sc.make_controller(), seed=0)
    assert len(tr.actual) == 9


def test_ideal_scenario_has_zero_endpoint_error():
    sc = load_scenario(next(p for p in SCENARIOS if p.stem == "ideal"))
    e = endpoint_error(sc.simulator.run(sc.make_controller(), seed=0))
    assert e.position_error < 1e-9 and abs(e.dtheta) < 1e-9


def test_unknown_key_is_rejected(tmp_path):
    src = next(p for p in SCENARIOS if p.stem == "ideal").read_text()
    bad = tmp_path / "bad.toml"
    bad.write_text(src.replace("[sensor]", "[sensor]\npositon_std = 1.0"))
    with pytest.raises(ValueError, match="positon_std"):
        load_scenario(bad)


def test_monte_carlo_is_reproducible():
    sc = load_scenario(next(p for p in SCENARIOS if p.stem == "combined"))
    a = [endpoint_error(t) for t in run_many(sc, 10, 100)]
    b = [endpoint_error(t) for t in run_many(sc, 10, 100)]
    assert a == b


def test_summarize_ci_contains_mean_and_is_ordered():
    import numpy as np

    s = summarize(np.arange(100.0))
    assert s["ci95_low"] < s["mean"] < s["ci95_high"] and math.isclose(s["mean"], 49.5)


def test_cli_run_and_mc_write_plots(tmp_path, capsys):
    sc = next(p for p in SCENARIOS if p.stem == "combined")
    main(["run", str(sc), "--plot", str(tmp_path / "new_dir" / "t.png")])
    main(["mc", str(sc), "-n", "20", "--plot", str(tmp_path / "e.png")])
    assert (tmp_path / "new_dir" / "t.png").stat().st_size > 1000 and (
        tmp_path / "e.png"
    ).stat().st_size > 1000
    assert "position error" in capsys.readouterr().out

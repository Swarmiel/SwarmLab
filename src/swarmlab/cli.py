"""Command line: `swarmlab run <scenario>` and `swarmlab mc <scenario>`."""

from __future__ import annotations

import argparse
import math

import numpy as np

from .metrics import endpoint_error, run_many, summarize
from .scenario import load_scenario
from .viz import plot_endpoints, plot_trace


def _cmd_run(a: argparse.Namespace) -> None:
    sc = load_scenario(a.scenario)
    seed = sc.seed if a.seed is None else a.seed
    tr = sc.simulator.run(sc.make_controller(), seed=seed)
    e = endpoint_error(tr)
    print(f"scenario={sc.name} seed={seed}")
    print(
        f"endpoint error: dx={e.dx:+.4f} m  dy={e.dy:+.4f} m  "
        f"position={e.position_error:.4f} m  heading={math.degrees(e.dtheta):+.3f} deg  "
        f"collisions={e.collisions}"
    )
    if a.plot:
        plot_trace(tr, sc.simulator, a.plot, f"{sc.name} (seed {seed})")
        print(f"wrote {a.plot}")


def _cmd_mc(a: argparse.Namespace) -> None:
    sc = load_scenario(a.scenario)
    traces = run_many(sc, a.n, a.seed)
    errs = [endpoint_error(t) for t in traces]
    print(f"scenario={sc.name} n={a.n} base_seed={sc.seed if a.seed is None else a.seed}")
    for label, vals in [
        ("dx [m]", [e.dx for e in errs]),
        ("dy [m]", [e.dy for e in errs]),
        ("dtheta [deg]", [math.degrees(e.dtheta) for e in errs]),
        ("position error [m]", [e.position_error for e in errs]),
    ]:
        s = summarize(np.array(vals))
        print(
            f"  {label:20s} mean={s['mean']:+.4f} "
            f"(95% CI {s['ci95_low']:+.4f}..{s['ci95_high']:+.4f})"
            f"  std={s['std']:.4f}  median={s['median']:+.4f}  p95={s['p95']:+.4f}"
        )
    if a.plot:
        plot_endpoints(traces, sc.simulator, a.plot, sc.name)
        print(f"wrote {a.plot}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="swarmlab")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="one run; print endpoint error, optionally plot trajectories")
    r.add_argument("scenario")
    r.add_argument("--seed", type=int, default=None, help="override the scenario seed")
    r.add_argument("--plot", metavar="PNG")
    r.set_defaults(fn=_cmd_run)
    m = sub.add_parser("mc", help="Monte Carlo: n runs with consecutive seeds")
    m.add_argument("scenario")
    m.add_argument("-n", type=int, default=200)
    m.add_argument("--seed", type=int, default=None, help="base seed")
    m.add_argument("--plot", metavar="PNG")
    m.set_defaults(fn=_cmd_mc)
    x = sub.add_parser("explore", help="interactive sliders in the browser (localhost)")
    x.add_argument("--port", type=int, default=8000)
    x.set_defaults(fn=lambda a: __import__("swarmlab.explore", fromlist=["serve"]).serve(a.port))
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()

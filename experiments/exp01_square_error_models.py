"""Experiment 01: how do motion error models affect the endpoint of an open-loop square?

Runs every scenario in scenarios/exp01/ for N seeds (identical seeds across scenarios, so
differences come from the error model, not from luck) and writes:
  results/exp01/runs.csv      one row per (scenario, seed): raw endpoint errors
  results/exp01/summary.json  per-scenario statistics + provenance (versions, commit, config hash)

Everything printed/written is measured from the simulator, never hand-entered.

Usage: uv run python experiments/exp01_square_error_models.py [-n 300] [--seed 1000]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np

import swarmlab
from swarmlab.metrics import endpoint_error, run_many, summarize
from swarmlab.scenario import load_scenario

ROOT = Path(__file__).resolve().parent.parent


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=300, help="runs per scenario")
    ap.add_argument("--seed", type=int, default=1000, help="base seed (shared by all scenarios)")
    ap.add_argument("--out", default=str(ROOT / "results" / "exp01"))
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted((ROOT / "scenarios" / "exp01").glob("*.toml"))

    summary: dict = {
        "provenance": {
            "swarmlab": swarmlab.__version__,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "git_commit": _git_commit(),
            "n_per_scenario": a.n,
            "base_seed": a.seed,
        },
        "scenarios": {},
    }
    with (out / "runs.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["scenario", "seed", "dx_m", "dy_m", "dtheta_deg", "position_error_m", "collisions"]
        )
        for path in files:
            sc = load_scenario(path)
            errs = [endpoint_error(t) for t in run_many(sc, a.n, a.seed)]
            for i, e in enumerate(errs):
                w.writerow(
                    [
                        sc.name,
                        a.seed + i,
                        e.dx,
                        e.dy,
                        math.degrees(e.dtheta),
                        e.position_error,
                        e.collisions,
                    ]
                )
            cols = {
                "dx_m": [e.dx for e in errs],
                "dy_m": [e.dy for e in errs],
                "dtheta_deg": [math.degrees(e.dtheta) for e in errs],
                "position_error_m": [e.position_error for e in errs],
            }
            summary["scenarios"][sc.name] = {
                "config_sha256": hashlib.sha256(path.read_bytes()).hexdigest()[:16],
                "mean_collisions": float(np.mean([e.collisions for e in errs])),
                **{k: summarize(np.array(v)) for k, v in cols.items()},
            }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    print(f"n={a.n} per scenario, base_seed={a.seed}  (results in {out})\n")
    print(
        f"{'scenario':18s} {'mean dx':>9s} {'mean dy':>9s} {'mean dθ°':>9s} "
        f"{'std dθ°':>8s} {'mean |err| m':>13s} {'p95 |err| m':>12s}"
    )
    for name, s in summary["scenarios"].items():
        print(
            f"{name:18s} {s['dx_m']['mean']:+9.3f} {s['dy_m']['mean']:+9.3f} "
            f"{s['dtheta_deg']['mean']:+9.2f} {s['dtheta_deg']['std']:8.2f} "
            f"{s['position_error_m']['mean']:13.3f} {s['position_error_m']['p95']:12.3f}"
        )


if __name__ == "__main__":
    sys.exit(main())

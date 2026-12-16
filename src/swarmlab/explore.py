"""Interactive explorer: `swarmlab explore` serves a local page with parameter sliders.

Standard library only. The browser page just draws; every number comes from the same Simulator
used by the tests and experiments (one source of truth). Binds to 127.0.0.1 only.

The aggregate (Monte Carlo) view is computed only when asked for, so you can state a prediction
before looking at it.

The page lives in web/explorer.html and only draws what /api/run returns: it contains no
simulation or controller logic. Response fields (all produced by the simulator):
  actual_poses / expected_poses  [[x, y, theta_rad], ...] at every command boundary
                                  (index 0 = start, index k = after command k), full precision
  actual / expected              the same states, XY only, rounded to 5 decimals (legacy)
  world                          {width, height, robot_radius, obstacles: [[x0, y0, x1, y1], ...]}
  single, endpoints, stats, n    as before (endpoints/stats/n only with aggregate=1)
Poses are recorded states. Anything drawn *between* two boundaries is the page's interpolation.
"""

from __future__ import annotations

import json
import math
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from .controllers import open_loop_square
from .errors import MotionErrorModel
from .geometry import Pose
from .metrics import endpoint_error, summarize
from .sim import Simulator
from .world import World

PAGE_PATH = Path(__file__).parent / "web" / "explorer.html"

# name: (default, min, max). Percentages and degrees, as shown on the sliders.
PARAMS = {
    "side": (4.0, 1.0, 8.0),
    "dist_scale_bias_pct": (0.0, -20.0, 20.0),
    "dist_noise_pct": (0.0, 0.0, 20.0),
    "turn_offset_deg": (0.0, -15.0, 15.0),
    "turn_scale_bias_pct": (0.0, -20.0, 20.0),
    "turn_noise_deg": (0.0, 0.0, 15.0),
    "seed": (0, 0, 10_000),
    "n": (300, 10, 2000),
}


def _clean(q: dict[str, list[str]]) -> dict[str, float]:
    out = {}
    for k, (default, lo, hi) in PARAMS.items():
        v = float(q[k][0]) if k in q else default
        if not math.isfinite(v):
            raise ValueError(f"{k} must be finite")
        out[k] = min(max(v, lo), hi)
    return out


def _simulator(p: dict[str, float]) -> Simulator:
    return Simulator(
        World(10.0, 10.0),
        Pose(2.0, 2.0, 0.0),
        motion_errors=MotionErrorModel(
            dist_scale_bias=p["dist_scale_bias_pct"] / 100,
            dist_noise_rel=p["dist_noise_pct"] / 100,
            turn_offset_rad=math.radians(p["turn_offset_deg"]),
            turn_scale_bias=p["turn_scale_bias_pct"] / 100,
            turn_noise_std_rad=math.radians(p["turn_noise_deg"]),
        ),
    )


def _xy(poses) -> list[list[float]]:
    return [[round(q.x, 5), round(q.y, 5)] for q in poses]


def _poses(poses) -> list[list[float]]:
    """Recorded states, unrounded: [x, y, theta (radians, wrapped to (-pi, pi])]."""
    return [[q.x, q.y, q.theta] for q in poses]


def _world(sim: Simulator) -> dict:
    w = sim.world
    return {
        "width": w.width,
        "height": w.height,
        "robot_radius": sim.robot_radius,
        "obstacles": [[o.x_min, o.y_min, o.x_max, o.y_max] for o in w.obstacles],
    }


def compute(q: dict[str, list[str]], aggregate: bool) -> dict:
    p = _clean(q)
    sim = _simulator(p)
    seed, n = int(p["seed"]), int(p["n"])
    tr = sim.run(open_loop_square(p["side"]), seed=seed)
    e = endpoint_error(tr)
    res = {
        "expected": _xy(tr.expected),
        "actual": _xy(tr.actual),
        "expected_poses": _poses(tr.expected),
        "actual_poses": _poses(tr.actual),
        "world": _world(sim),
        "single": {
            "dx": e.dx,
            "dy": e.dy,
            "position_error": e.position_error,
            "dtheta_deg": math.degrees(e.dtheta),
        },
    }
    if aggregate:
        errs, ends = [], []
        for i in range(n):
            t = sim.run(open_loop_square(p["side"]), seed=seed + i)
            errs.append(endpoint_error(t))
            ends.append(t.actual[-1])
        cols = {
            "dx": [x.dx for x in errs],
            "dy": [x.dy for x in errs],
            "dtheta_deg": [math.degrees(x.dtheta) for x in errs],
            "position_error": [x.position_error for x in errs],
        }
        res["endpoints"] = _xy(ends)
        res["stats"] = {k: summarize(np.array(v)) for k, v in cols.items()}
        res["n"] = n
    return res


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        url = urlparse(self.path)
        try:
            if url.path == "/":
                body, ctype = PAGE_PATH.read_bytes(), "text/html; charset=utf-8"
            elif url.path == "/api/run":
                q = parse_qs(url.query)
                body = json.dumps(compute(q, aggregate=q.get("aggregate") == ["1"])).encode()
                ctype = "application/json"
            else:
                self.send_error(404)
                return
        except (ValueError, KeyError) as exc:
            self.send_error(400, str(exc))
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:  # keep the terminal quiet
        pass


def serve(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), _Handler)
    print(f"SwarmLab explorer on http://localhost:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()

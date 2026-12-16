"""Interactive explorer: `swarmlab explore` serves a local page with parameter sliders.

Standard library only. The browser page just draws; every number comes from the same Simulator
used by the tests and experiments (one source of truth). Binds to 127.0.0.1 only.

The aggregate (Monte Carlo) view is computed only when asked for, so you can state a prediction
before looking at it.
"""

from __future__ import annotations

import json
import math
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np

from .controllers import open_loop_square
from .errors import MotionErrorModel
from .geometry import Pose
from .metrics import endpoint_error, summarize
from .sim import Simulator
from .world import World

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


def compute(q: dict[str, list[str]], aggregate: bool) -> dict:
    p = _clean(q)
    sim = _simulator(p)
    seed, n = int(p["seed"]), int(p["n"])
    tr = sim.run(open_loop_square(p["side"]), seed=seed)
    e = endpoint_error(tr)
    res = {
        "expected": _xy(tr.expected),
        "actual": _xy(tr.actual),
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
                body, ctype = PAGE.encode(), "text/html; charset=utf-8"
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


_LABELS = {
    "side": "side length (m)",
    "dist_scale_bias_pct": "distance scale bias (%)  [systematic]",
    "dist_noise_pct": "distance noise, std (% of distance)  [random]",
    "turn_offset_deg": "turn offset (deg per turn)  [systematic]",
    "turn_scale_bias_pct": "turn scale bias (%)  [systematic]",
    "turn_noise_deg": "turn noise, std (deg)  [random]",
    "seed": "seed (individual run / first Monte Carlo seed)",
    "n": "number of Monte Carlo runs",
}

PAGE = (
    """<!doctype html><meta charset="utf-8"><title>SwarmLab explorer</title>
<style>
body{font:14px system-ui,sans-serif;margin:16px;display:flex;gap:24px;flex-wrap:wrap}
#ctl{width:360px} label{display:block;margin-top:8px}
input[type=range]{width:100%} .v{float:right;font-variant-numeric:tabular-nums}
button{margin:12px 6px 0 0;padding:6px 12px}
canvas{border:1px solid #888;background:#fff}
pre{background:#f3f3f3;padding:8px;min-height:5em;white-space:pre-wrap}
.k{color:#555;font-size:12px}
</style>
<div id="ctl"><h3>Open-loop square (start 2,2; heading 0; arena 10x10)</h3><div id="sliders"></div>
<button id="reset">Reset to ideal</button>
<button id="reveal">Reveal aggregate (Monte Carlo)</button>
<label><input type="checkbox" id="auto"> keep aggregate on while moving sliders</label>
<p class="k">Single run (seed above) updates live. The aggregate is computed only when you ask:
write your prediction first.</p>
<h4>Single run endpoint error (actual - expected)</h4><pre id="single"></pre>
<h4>Aggregate</h4><pre id="agg">hidden - predict first</pre></div>
<canvas id="cv" width="640" height="640"></canvas>
<script>
const P = """
    + json.dumps(
        {k: {"def": v[0], "min": v[1], "max": v[2], "label": _LABELS[k]} for k, v in PARAMS.items()}
    )
    + """;
const S = document.getElementById('sliders'), vals = {};
for (const [k, d] of Object.entries(P)) {
  const step = (d.max - d.min) > 100 ? 1 : 0.1;
  S.insertAdjacentHTML('beforeend', `<label>${d.label}<span class="v" id="v_${k}"></span>
    <input type="range" id="${k}" min="${d.min}" max="${d.max}" step="${step}" value="${d.def}"></label>`);
}
const q = (agg) => Object.keys(P).map(k => k + '=' + document.getElementById(k).value).join('&') + (agg ? '&aggregate=1' : '');
const W = 10, cv = document.getElementById('cv'), g = cv.getContext('2d');
const X = x => 20 + x / W * 600, Y = y => 620 - y / W * 600;
function path(pts, color, dash) {
  g.strokeStyle = color; g.setLineDash(dash); g.lineWidth = 2; g.beginPath();
  pts.forEach((p, i) => i ? g.lineTo(X(p[0]), Y(p[1])) : g.moveTo(X(p[0]), Y(p[1]))); g.stroke();
  g.setLineDash([]); g.fillStyle = color; pts.forEach(p => { g.beginPath(); g.arc(X(p[0]), Y(p[1]), 3, 0, 7); g.fill(); });
}
function draw(r) {
  g.clearRect(0, 0, 640, 640); g.strokeStyle = '#000'; g.strokeRect(X(0), Y(W), 600, 600);
  g.strokeStyle = '#eee'; g.setLineDash([]); g.lineWidth = 1;
  for (let i = 1; i < W; i++) { g.beginPath(); g.moveTo(X(i), Y(0)); g.lineTo(X(i), Y(W)); g.moveTo(X(0), Y(i)); g.lineTo(X(W), Y(i)); g.stroke(); }
  if (r.endpoints) { g.fillStyle = 'rgba(214,39,40,0.35)'; r.endpoints.forEach(p => { g.beginPath(); g.arc(X(p[0]), Y(p[1]), 3, 0, 7); g.fill(); }); }
  path(r.expected, '#1f77b4', [6, 5]); path(r.actual, '#d62728', []);
}
const f = (x, d) => (x >= 0 ? '+' : '') + x.toFixed(d);
function show(r) {
  draw(r); const s = r.single;
  document.getElementById('single').textContent =
    `dx ${f(s.dx,3)} m   dy ${f(s.dy,3)} m\\n|position error| ${s.position_error.toFixed(3)} m\\nheading error ${f(s.dtheta_deg,2)} deg`;
  if (r.stats) {
    const row = (n, t, d) => `${n.padEnd(15)} mean ${f(t.mean,d)}  (95% CI ${f(t.ci95_low,d)}..${f(t.ci95_high,d)})  std ${t.std.toFixed(d)}`;
    document.getElementById('agg').textContent = `n = ${r.n}\\n` + row('dx [m]', r.stats.dx, 3) + '\\n' + row('dy [m]', r.stats.dy, 3) + '\\n' +
      row('dtheta [deg]', r.stats.dtheta_deg, 2) + '\\n' + row('|pos err| [m]', r.stats.position_error, 3) +
      '\\n(red dots on canvas = final positions of all runs)';
  } else document.getElementById('agg').textContent = 'hidden - predict first';
}
async function run(agg) {
  for (const k in P) document.getElementById('v_' + k).textContent = document.getElementById(k).value;
  const r = await (await fetch('/api/run?' + q(agg))).json(); show(r);
}
document.querySelectorAll('input[type=range]').forEach(el => el.oninput = () => run(document.getElementById('auto').checked));
document.getElementById('reveal').onclick = () => run(true);
document.getElementById('reset').onclick = () => { for (const [k, d] of Object.entries(P)) document.getElementById(k).value = d.def; run(false); };
run(false);
</script>"""
)

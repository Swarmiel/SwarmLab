"""Visualization only. Reads a Trace; never feeds anything back into the simulation."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # file output; no display needed (works under WSL without a GUI)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from .sim import Simulator, Trace  # noqa: E402


def _prepare(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _draw_world(ax, sim: Simulator) -> None:
    w = sim.world
    ax.add_patch(Rectangle((0, 0), w.width, w.height, fill=False, ec="black", lw=1.5))
    for o in w.obstacles:
        ax.add_patch(
            Rectangle((o.x_min, o.y_min), o.x_max - o.x_min, o.y_max - o.y_min, fc="0.7", ec="0.3")
        )
    ax.set_xlim(-0.5, w.width + 0.5)
    ax.set_ylim(-0.5, w.height + 0.5)
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)


def plot_trace(tr: Trace, sim: Simulator, path: str, title: str = "") -> None:
    _prepare(path)
    fig, ax = plt.subplots(figsize=(6, 6))
    _draw_world(ax, sim)
    ax.plot(
        [p.x for p in tr.expected],
        [p.y for p in tr.expected],
        "--o",
        c="tab:blue",
        ms=4,
        label="expected (error-free)",
    )
    ax.plot(
        [p.x for p in tr.actual],
        [p.y for p in tr.actual],
        "-o",
        c="tab:red",
        ms=4,
        label="actual (ground truth)",
    )
    ax.scatter(
        [o.x for o in tr.observed],
        [o.y for o in tr.observed],
        s=10,
        c="tab:green",
        alpha=0.6,
        label="observed (noisy sensor)",
        zorder=3,
    )
    end = tr.actual[-1]
    ax.annotate(
        "",
        xy=(end.x + 0.5 * math.cos(end.theta), end.y + 0.5 * math.sin(end.theta)),
        xytext=(end.x, end.y),
        arrowprops={"arrowstyle": "->", "color": "tab:red"},
    )
    ax.set_title(title or "Expected vs actual trajectory")
    ax.legend(loc="upper right", fontsize=8)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def plot_endpoints(traces: list[Trace], sim: Simulator, path: str, title: str = "") -> None:
    """Scatter of final positions over many runs, around the expected endpoint."""
    _prepare(path)
    fig, ax = plt.subplots(figsize=(6, 6))
    exp = traces[0].expected[-1]
    ax.scatter(
        [t.actual[-1].x for t in traces],
        [t.actual[-1].y for t in traces],
        s=12,
        c="tab:red",
        alpha=0.5,
        label=f"actual endpoints (n={len(traces)})",
    )
    ax.scatter([exp.x], [exp.y], marker="*", s=200, c="tab:blue", label="expected endpoint")
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_title(title or "Final positions across runs")
    ax.legend(fontsize=8)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)

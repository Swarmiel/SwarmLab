# Technology choices

Written from general knowledge of these tools at the time of writing; none were benchmarked for this project. Re-evaluate when a concrete need appears.

| Need | Chosen | Why | Alternatives considered |
|---|---|---|---|
| Dependencies / venv | **uv** | Fast, lockfile (`uv.lock`) gives reproducible installs, one tool for venv+deps+run | pip+venv (no lock), poetry, conda |
| Numerics | **NumPy** | Needed for seeded `Generator` RNG streams; vectorisation later | pure Python |
| Optimization / stats | **SciPy** (not yet a dependency) | Add when a concrete need arises (estimation, assignment problems via `linear_sum_assignment`) | OR-Tools / PuLP for combinatorial allocation, to evaluate at stage 0.5 |
| Testing | **pytest + Hypothesis** | Property-based tests suit invariants (angle wrapping, never-inside-obstacle, determinism) | unittest |
| Plots | **Matplotlib** (Agg, to PNG) | Works headless (WSL, CI); no GUI dependency | pygame/arcade (interactive, heavier), Plotly |
| Scenario config | **TOML + dataclasses** | stdlib parser, readable, diff-friendly; unknown keys rejected | YAML (extra dep), Hydra/pydantic (heavier than needed now) |
| Simulation core | **hand-written (~300 lines)** | The research object *is* the information flow (truth/observation/belief); a small core keeps it explicit and fully understandable | **Mesa** (agent-based, grid/network oriented), **pymunk/Box2D** (rigid-body physics — overkill until pushing/transport), **Shapely** (geometry; worth adopting when obstacles stop being rectangles), **SimPy** (discrete-event; relevant for communication latency), PettingZoo/Gymnasium (RL APIs; no RL planned), **ROS/Gazebo/Webots** (excluded: no research question justifies them yet) |

Revisit triggers: non-rectangular obstacles → Shapely; pushing/carrying objects → pymunk or a simplified contact model; asynchronous communication → SimPy or own event queue.

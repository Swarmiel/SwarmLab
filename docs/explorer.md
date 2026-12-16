# Explorer UI

`uv run swarmlab explore` serves `src/swarmlab/web/explorer.html` (HTML + CSS + vanilla JS + SVG, no framework, no external assets) and one JSON endpoint, `/api/run`. The page contains no simulation or controller logic; every number it shows comes from the Python simulator.

## `/api/run` response

| Field | Meaning |
|---|---|
| `actual_poses`, `expected_poses` | `[[x, y, theta_rad], ...]`, one entry per command boundary (index 0 = start, index *k* = after command *k*). Full precision, theta wrapped to (-π, π]. `actual` is the ground truth; `expected` is error-free execution of the same commands. |
| `actual`, `expected` | The same states, XY only, rounded to 5 decimals (kept for compatibility). |
| `world` | `width`, `height`, `robot_radius`, `obstacles` as `[x_min, y_min, x_max, y_max]`, read from the simulator's own `World`. |
| `single` | Endpoint error of the single run at `seed`. |
| `endpoints`, `stats`, `n` | Monte Carlo output, present only with `aggregate=1`. Run *i* uses seed `seed + i`; run 0 is the single run. |

## Recorded vs. interpolated

- **Recorded (simulator output):** the poses at command boundaries. Tests assert they equal the `Trace` states exactly.
- **Interpolated (display only):** everything drawn between two boundaries, and the replay speed. Each segment is a pure move (heading unchanged, displacement along the heading) or a pure turn (position unchanged), so the interpolation is a straight line or an in-place rotation. The simulator itself advances moves in sub-steps and has no notion of continuous time, so replay time is not physical time.
- **Known limitation:** the page interpolates heading along the shortest arc. A single commanded turn larger than 180° would therefore be replayed the short way round, even though the recorded end pose is correct. Sliders currently cannot produce such a turn in the square scenario (largest: 90° · 1.2 + 15° plus noise), but noise at the extreme settings could in principle.
- **Collisions:** a blocked move ends at the recorded stop position; the interpolated segment shows the straight path up to it.

## Extending the UI

Show a capability only when the simulator implements it and the API returns it (multiple robots, per-robot colours, sensor range / field of view, communication links, objects, collection zones). The page must degrade gracefully when a field is absent, and a test should tie each new field to simulator state. No placeholder visuals for features that do not exist.

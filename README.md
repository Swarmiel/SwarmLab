# SwarmLab

Experimental research laboratory for multi-robot coordination, stochastic simulation, distributed intelligence and optimization under uncertainty.

**Central question:** under which conditions can individually imperfect agents collectively achieve reliable and efficient outcomes?

> **Status: milestone 0.1 — a minimal single-robot simulator.** There are no multi-robot strategies and no research findings yet. This is a personal learning and research project, not a validated framework. Results are reported only when produced by the code in this repository, together with the seeds and configs that generated them.

This is a new implementation; it contains no code from earlier or employer projects.

## Quick start

Requirements: Python ≥ 3.11 and [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`).

```bash
git clone https://github.com/Swarmiel/swarmlab.git
cd swarmlab
uv sync                      # creates .venv from the lockfile
uv run pytest                # tests
```

Minimal demonstration — a robot is told to drive a 4 m square open-loop, but every turn is 2° too large:

```bash
uv run swarmlab run scenarios/exp01/turn_offset.toml --plot out/demo.png
uv run swarmlab mc  scenarios/exp01/combined.toml -n 300 --plot out/endpoints.png
uv run python experiments/exp01_square_error_models.py   # all scenarios, writes results/exp01/
```

Interactive exploration (sliders in your browser, standard library only):

```bash
uv run swarmlab explore      # then open http://localhost:8000
```

See [docs/guided-session.md](docs/guided-session.md) for a prediction-first protocol and [docs/explorer.md](docs/explorer.md) for the UI/API contract (including what is recorded vs. interpolated in the replay).

`out/` and `results/` are git-ignored: they are regenerated from configs + seeds.

## Architecture

The central rule is a strict separation of information:

```
 ground truth ──sensor──▶ Observation ──controller──▶ Command ──error model + collisions──▶ new ground truth
 (world.py, sim.py)       (sensors.py)    (controllers.py)       (errors.py, sim.py)
```

| Module | Role | May read ground truth? |
|---|---|---|
| `world.py` | static world (bounds, obstacles) | is ground truth |
| `sim.py` | owns true robot state, executes commands, records `Trace` | yes |
| `errors.py` | motion error model (systematic bias vs. stochastic noise) | applied by sim |
| `sensors.py` | turns truth into an imperfect `Observation` | yes (that is its job) |
| `controllers.py` | decides `Command`s from `Observation`s only | **no** |
| `metrics.py` | endpoint error, Monte Carlo, summary statistics | yes (evaluation) |
| `scenario.py` | TOML → simulator + controller (unknown keys rejected) | – |
| `viz.py` | plots a `Trace` | read-only |
| `explore.py` + `web/explorer.html` | local server and browser UI; the page only draws `/api/run` output | evaluation only |

`tests/test_information.py` enforces the rule: strategy modules may not import ground-truth modules (AST check), and the simulator is spied on to confirm controllers receive exactly one `Observation` and nothing else. This reduces the risk of accidental leakage; it is not a proof (a determined strategy could still reach truth via Python introspection).

Reproducibility: one `SeedSequence(seed)` is split into independent motion and sensor streams. Every command consumes the same number of random draws regardless of noise settings, so scenarios compared at the same seed differ only through their error model (common random numbers).

Conventions: metres, radians internally (degrees in scenario files), heading 0 = +x, counter-clockwise positive.

## Current limitations

- One robot; discrete `Move`/`Turn` commands; sub-stepped collision checking (stop on contact, no sliding or physics).
- Errors: scale/offset bias and Gaussian noise per command. **No** drift, slippage, sensor bias/failure, correlated errors, communication, energy or dynamic obstacles yet.
- Sensor: i.i.d. Gaussian absolute pose reading, currently unused by the open-loop controller.
- Runtime/memory measurement and abstract resource budgets are not implemented yet.

## Project documents

- [ROADMAP.md](ROADMAP.md) — research questions and staged plan
- [docs/research-log.md](docs/research-log.md) — hypotheses, experiments, findings, limitations
- [docs/tech-choices.md](docs/tech-choices.md) — why these tools, what the alternatives are
- [AGENTS.md](AGENTS.md) — human/AI collaboration protocol

## License

[Apache-2.0](LICENSE).

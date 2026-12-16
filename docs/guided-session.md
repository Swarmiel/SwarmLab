# Guided session: understanding the simulator by experiment

Start the explorer: `uv run swarmlab explore`, then open <http://localhost:8000>. Blue dashed = expected path, teal = actual path (ground truth), red dots = Monte Carlo endpoints; ▶ Replay animates between recorded command states.

## The controls

| Control | Type | Meaning |
|---|---|---|
| side length | task | commanded length of each of the 4 sides |
| distance scale bias % | systematic | every move executes as `d · (1 + b)` |
| distance noise % | random | every move gets extra zero-mean noise, std = % of the commanded distance |
| turn offset deg | systematic | every turn executes with a fixed extra angle added |
| turn scale bias % | systematic | every turn executes as `a · (1 + b)` |
| turn noise deg | random | every turn gets extra zero-mean noise, std in degrees |
| seed | reproducibility | same parameters + same seed = same run, exactly |
| number of runs | Monte Carlo | how many seeds (`seed`, `seed+1`, …) the aggregate uses |

The expected path is the error-free execution of the same commands. The aggregate (final positions of all runs, mean ± 95% CI, std) stays hidden until you press **Reveal**.

## Protocol for each step

1. Set the controls, **do not** press Reveal.
2. Write down, in `docs/research-log.md`, for `dx`, `dy`, `dθ`: the expected *mean* and the expected *spread* (zero? nonzero? why?), as formulas where you can. Do this before looking at any number.
3. Look at one run (try several seeds). Does it match your picture?
4. Press Reveal. Compare. A mismatch is data about your model, not a failure; record it.

## Steps (questions only)

1. **Ideal.** All controls at 0. Does the square close? Why exactly, and to what numerical precision?
2. **Systematic angular error.** Turn offset only. Express the heading after each of the 4 turns, then the endpoint, as a function of the offset δ and the side L. Do different seeds differ? Should they?
3. **Systematic distance error.** Distance scale bias only. Before touching the slider: what do you expect the endpoint error to be, as a function of the bias b? Is "the path is wrong" the same statement as "the endpoint is wrong"?
4. **Random errors.** Distance noise only, then turn noise only. What should the mean endpoint error be? What should the spread be, and how should it grow with noise level? Which of the two noises do you expect to matter more, and does it depend on the side length?
5. **Combination.** Two or more errors at once. Can you predict the combined result from the individual ones? Which pieces add, and which do not? What does the endpoint cloud look like (centre, shape, orientation)?
6. **Beyond one lap.** (Needs the `laps` setting in a scenario file, not the sliders.) How should each error type scale with the number of laps?

## Things to question while you work

- The aggregate shows a mean and a CI. What does the CI tell you, and what does it not tell you?
- With 300 runs, how large an effect could you miss?
- Which of these errors could a robot detect from its own sensors, and which could it not? (Do not implement anything yet; just reason.)

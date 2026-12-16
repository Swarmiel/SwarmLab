# Research log

Rules: every entry states hypotheses *before* results; findings cite the command, config and seed range that produced them; negative and inconclusive results are recorded; no number appears here unless a run produced it. Interpretation belongs to the researcher.

---

## 2026-12-16 — Milestone 0.1: simulator infrastructure

- **Done:** minimal single-robot simulator, error model, noisy pose sensor, open-loop square controller, tests (incl. information-leakage checks), CI.
- **Verified by tests (not research findings):** the error-free square closes; same seed ⇒ identical traces; sensor noise settings do not alter the realised motion noise; robot never ends a step inside an obstacle.
- **Limitations:** see README. Collision handling is stop-on-contact only.
- **Decision:** licensed under Apache-2.0 (chosen by the researcher; permissive, with an explicit patent grant).

---

## Experiment 01 — Open-loop square under different error models

*Status: designed, not analysed.* Reproduce with `uv run python experiments/exp01_square_error_models.py`.

**Question:** how does each error type (scale bias, offset bias, noise; distance vs. rotation) shape the final position and heading of an open-loop square?

**Hypotheses (to be written by the researcher before reading the output):**

- H1: …
- H2: …

**Predictions to make first:** for each scenario in `scenarios/exp01/`, what should mean and spread of (dx, dy, dθ) be, and why?

**Findings:** none recorded yet.

**Limitations to keep in mind:** error magnitudes in the shipped scenarios are arbitrary starting values, not calibrated to any real robot; one geometry (4 m side, one lap); normal-approximation CIs.

# AGENTS.md — collaboration protocol

This file tells AI coding agents (and humans) how work is split in this repository.

## Purpose

SwarmLab is a research and learning project. The aim is the researcher's understanding and the credibility of the results, not the amount of code produced.

## Division of responsibility

**The agent owns:** scaffolding, simulation infrastructure, dependency management, peripheral debugging, visualization, experiment instrumentation, test infrastructure, reproducible execution.

**The researcher owns:** research questions, mathematical models, algorithm design/choice, identifying assumptions and failure modes, evaluation criteria, interpreting results, deciding what to investigate next.

## Rules for agents

1. **Do not solve the central intellectual problem of an experiment** (e.g. the error-correction strategy, the coordination algorithm) unless explicitly asked. Offer questions, counter-examples and formalization help first.
2. **Teach before testing.** Introduce an unfamiliar concept briefly, then check understanding. Challenge reasoning constructively; do not just agree.
3. **Discuss design before implementing** new strategies: model, mathematical properties, expected limitations, failure modes.
4. **Information separation is mandatory:** ground truth → observations → beliefs → decisions → outcomes. Strategies may use only permitted information. Any new strategy module must be added to `STRATEGY_MODULES` in `tests/test_information.py`.
5. **Never fabricate results.** Numbers in docs come from runs of this code, with seed and config recorded. Mark illustrative figures as such. Report negative results, uncertainty and limitations. Do not claim maturity or achievements that do not exist.
6. **Reproducibility:** deterministic seeds, configs in `scenarios/`, same-seed comparisons across conditions, provenance in outputs.
7. **Keep it small.** The whole codebase should stay readable by the researcher in one sitting. Prefer deleting to adding. No ROS/Gazebo/RL frameworks/physics engines unless a written research question justifies them.
8. **Confirm before** outward-facing or hard-to-reverse actions (publishing, license choice, deleting data).
9. **No proprietary or employer-owned code** may be copied in. Everything here is new.

## Workflow

`uv sync` → `uv run ruff check . && uv run ruff format --check .` → `uv run pytest` before every commit. CI runs the same.

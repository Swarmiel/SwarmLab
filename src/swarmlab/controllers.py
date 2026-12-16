"""DECISIONS: controllers choose commands from observations only.

This module must not import `world`, `sim` or `errors` (ground truth / error internals).
tests/test_information.py enforces it by inspecting imports.

A controller is any object with `act(obs) -> Command | None` (None means "mission finished").
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

from .sensors import Observation


@dataclass(frozen=True)
class Move:
    distance: float  # metres, along current heading (negative = reverse)


@dataclass(frozen=True)
class Turn:
    angle: float  # radians, counter-clockwise positive


Command = Move | Turn


class Controller(Protocol):
    def act(self, obs: Observation) -> Command | None: ...


class OpenLoopPath:
    """Plays back a fixed command list and ignores every observation (open loop)."""

    def __init__(self, commands: list[Command]):
        self._commands = list(commands)
        self._i = 0

    def act(self, obs: Observation) -> Command | None:
        if self._i >= len(self._commands):
            return None
        cmd = self._commands[self._i]
        self._i += 1
        return cmd


def square_commands(side: float, laps: int = 1) -> list[Command]:
    """Move `side`, turn +90 degrees, repeated 4 times per lap (counter-clockwise square)."""
    return [c for _ in range(4 * laps) for c in (Move(side), Turn(math.pi / 2))]


def open_loop_square(side: float, laps: int = 1) -> OpenLoopPath:
    return OpenLoopPath(square_commands(side, laps))

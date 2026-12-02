"""Puzzle ids, generation and daily puzzles."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from .board import GlowGridError, check_size, format_board, parse_board, presses_to_state
from .rng import SplitMix64
from .solver import min_solution
from .solver import par as solver_par

DIFFICULTIES = ("easy", "normal", "hard")
_SCRAMBLE = {"easy": 3, "normal": 6, "hard": 10}
_ID_RE = re.compile(r"([0-9]+):(easy|normal|hard):([0-9]+)")


@dataclass(frozen=True)
class Puzzle:
    """A solvable puzzle with its optimal solution."""

    size: int
    state: int
    par: int
    solution: int
    id: str
    difficulty: str | None = None
    seed: int | None = None


def parse_puzzle_id(text: str) -> tuple[int, str, int]:
    """Parse ``<size>:<difficulty>:<seed>`` into its parts.

    Raises:
        GlowGridError: If the id is malformed or out of range.
    """
    m = _ID_RE.fullmatch(text)
    if not m:
        raise GlowGridError(f"invalid puzzle id {text!r}; expected size:difficulty:seed, e.g. 5:normal:20261202")
    size, seed = int(m.group(1)), int(m.group(3))
    check_size(size)
    if seed >= 1 << 64:
        raise GlowGridError("seed must be below 2**64")
    return size, m.group(2), seed


def format_puzzle_id(size: int, difficulty: str, seed: int) -> str:
    """Return the canonical puzzle id."""
    return f"{size}:{difficulty}:{seed}"


def new_puzzle(size: int = 5, difficulty: str = "normal", seed: int = 0) -> Puzzle:
    """Generate the puzzle for ``size``, ``difficulty`` and ``seed`` deterministically."""
    check_size(size)
    if difficulty not in _SCRAMBLE:
        raise GlowGridError(f"unknown difficulty {difficulty!r}; choose easy, normal or hard")
    if not 0 <= seed < 1 << 64:
        raise GlowGridError("seed must be in 0..2**64-1")
    cells_n = size * size
    k = min(_SCRAMBLE[difficulty], cells_n // 2)
    rng = SplitMix64(seed)
    for _ in range(1000):
        cells = list(range(cells_n))
        for i in range(k):
            j = i + rng.next() % (cells_n - i)
            cells[i], cells[j] = cells[j], cells[i]
        x = 0
        for c in cells[:k]:
            x |= 1 << c
        state = presses_to_state(size, x)
        if state == 0:
            continue
        p = solver_par(size, state)
        if p is None or p < 2:
            continue
        sol = min_solution(size, state)
        assert sol is not None
        return Puzzle(size, state, p, sol, format_puzzle_id(size, difficulty, seed), difficulty, seed)
    raise GlowGridError("could not generate a puzzle after 1000 attempts")


def puzzle_from_id(text: str) -> Puzzle:
    """Build the puzzle named by a puzzle id."""
    return new_puzzle(*parse_puzzle_id(text))


def custom_puzzle(board: str) -> Puzzle:
    """Build a puzzle from a user board.

    Raises:
        GlowGridError: If the board is invalid, unsolvable or already solved.
    """
    n, state = parse_board(board)
    if state == 0:
        raise GlowGridError("the board is already solved")
    sol = min_solution(n, state)
    if sol is None:
        raise GlowGridError(f"the board {format_board(n, state)} cannot be solved")
    return Puzzle(n, state, sol.bit_count(), sol, "custom")


def parse_date(text: str) -> dt.date:
    """Parse ``YYYY-MM-DD``."""
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            return dt.date.fromisoformat(text)
    except ValueError:
        pass
    raise GlowGridError(f"invalid date {text!r}; expected YYYY-MM-DD")


def daily_puzzle(date: dt.date | None = None, size: int = 5, difficulty: str = "normal") -> Puzzle:
    """Return the daily puzzle for a UTC date (today UTC by default)."""
    d = date or dt.datetime.now(dt.timezone.utc).date()
    return new_puzzle(size, difficulty, int(d.strftime("%Y%m%d")))

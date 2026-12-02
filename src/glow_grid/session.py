"""Game session with undo, reset, hints and rating."""

from __future__ import annotations

from .board import format_board, press_mask
from .puzzles import Puzzle
from .solver import hint_cell


def rating(moves: int, par: int, hints: int) -> str:
    """Return PERFECT, GREAT, GOOD or SOLVED for a finished game."""
    e = moves - par
    if e == 0 and hints == 0:
        return "PERFECT"
    if e <= 2:
        return "GREAT"
    if e <= 6:
        return "GOOD"
    return "SOLVED"


class Session:
    """State of one game in progress."""

    def __init__(self, puzzle: Puzzle) -> None:
        """Start a session for ``puzzle``."""
        self.puzzle = puzzle
        self.state = puzzle.state
        self.stack: list[int] = []
        self.undos = 0
        self.hints = 0

    @property
    def moves(self) -> int:
        """Number of presses currently on the stack."""
        return len(self.stack)

    @property
    def solved(self) -> bool:
        """Whether every light is off."""
        return self.state == 0

    def press(self, cell: int) -> bool:
        """Press a cell; False if the game is finished."""
        if self.solved:
            return False
        self.state ^= press_mask(self.puzzle.size, cell)
        self.stack.append(cell)
        return True

    def undo(self) -> bool:
        """Undo the last press; False if impossible."""
        if self.solved or not self.stack:
            return False
        self.state ^= press_mask(self.puzzle.size, self.stack.pop())
        self.undos += 1
        return True

    def reset(self) -> bool:
        """Restore the initial board; False if solved."""
        if self.solved:
            return False
        self.state = self.puzzle.state
        self.stack.clear()
        return True

    def hint(self) -> int | None:
        """Return the next cell of an optimal solution, counting the hint."""
        if self.solved:
            return None
        self.hints += 1
        return hint_cell(self.puzzle.size, self.state)

    def rating(self) -> str | None:
        """Return the rating once solved, else None."""
        return rating(self.moves, self.puzzle.par, self.hints) if self.solved else None

    def share_text(self) -> str:
        """Return the shareable result text.

        Raises:
            ValueError: If the game is not solved yet.
        """
        if not self.solved:
            raise ValueError("share text is only available for solved puzzles")
        p = self.puzzle
        head = f"Glow Grid {p.id}"
        stats = f"par {p.par} moves {self.moves} hints {self.hints} {self.rating()}"
        rows = format_board(p.size, p.state).split("/")
        return chr(10).join([head, stats, *rows])

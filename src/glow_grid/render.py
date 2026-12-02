"""Board and status rendering."""

from __future__ import annotations

import re

from .session import Session

ESC = chr(27)
ANSI_RE = re.compile(ESC + r"\[[0-9;]*m")


def render_board(n: int, state: int, cursor: int | None = None, hint: int | None = None, color: bool = False) -> str:
    """Render a board with 3-character cells.

    Args:
        n: Board size.
        state: Bitmask of lit cells.
        cursor: Cell shown in square brackets.
        hint: Cell shown in angle brackets (the cursor wins).
        color: Wrap cells in ANSI colour sequences.
    """
    rows = []
    for r in range(n):
        parts = []
        for c in range(n):
            i = r * n + c
            lit = bool(state >> i & 1)
            ch = "O" if lit else "."
            if i == cursor:
                cell, special = f"[{ch}]", True
            elif i == hint:
                cell, special = f"<{ch}>", True
            else:
                cell, special = f" {ch} ", False
            if color:
                codes = ("1;33" if lit else "2") + (";7" if special else "")
                cell = f"{ESC}[{codes}m{cell}{ESC}[0m"
            parts.append(cell)
        rows.append("".join(parts))
    return chr(10).join(rows)


def render_status(session: Session) -> str:
    """Return the one-line status of a session."""
    p = session.puzzle
    return f"{p.id}  par {p.par}  moves {session.moves}  undos {session.undos}  hints {session.hints}"

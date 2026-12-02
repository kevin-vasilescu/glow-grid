"""Line-mode game loop."""

from __future__ import annotations

from typing import TextIO

from .render import render_board, render_status
from .session import Session


def run_line_mode(session: Session, inp: TextIO, out: TextIO, color: bool = False) -> None:
    """Play ``session`` using line-oriented commands until solved or quit."""
    n = session.puzzle.size
    hint: int | None = None

    def show(msg: str | None = None) -> None:
        if msg:
            print(msg, file=out)
        print(render_board(n, session.state, hint=hint, color=color), file=out)
        print(render_status(session), file=out)
        if not session.solved:
            print("> ", end="", file=out, flush=True)

    show()
    while not session.solved:
        line = inp.readline()
        if not line:
            break
        cmd = line.strip().lower()
        hint = None
        msg: str | None = None
        parts = cmd.split()
        if cmd in ("q", "quit"):
            break
        if cmd in ("u", "undo"):
            msg = None if session.undo() else "Nothing to undo."
        elif cmd == "reset":
            session.reset()
        elif cmd in ("?", "hint"):
            hint = session.hint()
            if hint is not None:
                msg = f"Hint: row {hint // n + 1}, column {hint % n + 1}"
        elif len(parts) == 2 and all(p.lstrip("-").isdigit() for p in parts):
            r, c = int(parts[0]), int(parts[1])
            if 1 <= r <= n and 1 <= c <= n:
                session.press((r - 1) * n + c - 1)
            else:
                msg = f"Row and column must be between 1 and {n}."
        elif cmd:
            msg = "Unknown command. Use 'R C', u, reset, ?, or q."
        show(msg)
    if session.solved:
        print("Solved!", file=out)
        print(f"Rating: {session.rating()}", file=out)
        print(session.share_text(), file=out)
    else:
        print(file=out)
        print(f"Quit. Resume with puzzle {session.puzzle.id}", file=out)
        print(render_status(session), file=out)

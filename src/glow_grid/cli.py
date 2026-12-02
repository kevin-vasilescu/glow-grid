"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .board import GlowGridError, format_board, parse_board, press_mask
from .puzzles import (
    DIFFICULTIES,
    Puzzle,
    custom_puzzle,
    daily_puzzle,
    new_puzzle,
    parse_date,
    puzzle_from_id,
)
from .session import Session
from .solver import solutions
from .tui import run_line_mode


def _add_selection(p: argparse.ArgumentParser) -> None:
    p.add_argument("--size", type=int)
    p.add_argument("--difficulty", choices=DIFFICULTIES)
    p.add_argument("--seed", type=int)
    p.add_argument("--puzzle", metavar="ID")
    p.add_argument("--board")
    p.add_argument("--daily", action="store_true")
    p.add_argument("--date")


def _build() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="glowgrid", description="Glow Grid puzzle game")
    ap.add_argument("--version", action="version", version=f"glowgrid {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    play = sub.add_parser("play", help="play a puzzle")
    _add_selection(play)
    play.add_argument("--no-color", action="store_true")
    play.add_argument("--line-mode", action="store_true")
    new = sub.add_parser("new", help="print a puzzle")
    _add_selection(new)
    new.add_argument("--json", action="store_true")
    solve = sub.add_parser("solve", help="solve a board")
    solve.add_argument("board", nargs="?")
    solve.add_argument("--file")
    solve.add_argument("--all", action="store_true")
    solve.add_argument("--steps", action="store_true")
    solve.add_argument("--json", action="store_true")
    return ap


def _select(ap: argparse.ArgumentParser, a: argparse.Namespace) -> Puzzle:
    explicit = a.puzzle is not None or a.board is not None
    others = a.size is not None or a.difficulty is not None or a.seed is not None or a.daily
    if explicit and others:
        ap.error("--puzzle/--board cannot be combined with --size, --difficulty, --seed or --daily")
    if a.puzzle is not None:
        return puzzle_from_id(a.puzzle)
    if a.board is not None:
        return custom_puzzle(a.board)
    if a.date is not None and not a.daily:
        ap.error("--date requires --daily")
    if a.daily and a.seed is not None:
        ap.error("--daily cannot be combined with --seed")
    size = a.size if a.size is not None else 5
    diff = a.difficulty or "normal"
    if a.daily:
        return daily_puzzle(parse_date(a.date) if a.date else None, size, diff)
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10**8)
    return new_puzzle(size, diff, seed)


def _puzzle_dict(p: Puzzle) -> dict[str, object]:
    return {
        "board": format_board(p.size, p.state),
        "difficulty": p.difficulty,
        "id": p.id,
        "par": p.par,
        "seed": p.seed,
        "size": p.size,
        "solution": format_board(p.size, p.solution),
    }


def _cells(n: int, x: int) -> list[str]:
    return [f"{i // n + 1},{i % n + 1}" for i in range(n * n) if x >> i & 1]


def _read_board_text(a: argparse.Namespace) -> str:
    if a.file:
        try:
            return Path(a.file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise GlowGridError(f"cannot read {a.file}: {e}") from e
    if a.board == "-":
        return sys.stdin.read()
    if a.board is not None:
        return str(a.board)
    raise GlowGridError("provide a BOARD, '-' for stdin, or --file PATH")


def _solve(a: argparse.Namespace) -> int:
    n, s = parse_board(_read_board_text(a))
    sols = solutions(n, s)
    if a.json:
        data: dict[str, object] = {"board": format_board(n, s), "size": n, "solvable": bool(sols)}
        if sols:
            data.update(par=sols[0].bit_count(), solution=format_board(n, sols[0]), press=_cells(n, sols[0]))
            if a.all:
                data["solutions"] = [{"board": format_board(n, x), "weight": x.bit_count()} for x in sols]
        print(json.dumps(data, sort_keys=True))
        return 0
    if not sols:
        print("UNSOLVABLE")
        return 0
    best = sols[0]
    print(f"par {best.bit_count()}")
    print(f"solution {format_board(n, best)}")
    print("press (row,col): " + " ".join(_cells(n, best)))
    if a.all:
        for x in sols:
            print(f"weight {x.bit_count()} {format_board(n, x)}")
    if a.steps:
        state = s
        print(f"start {format_board(n, state)}")
        for i in range(n * n):
            if best >> i & 1:
                state ^= press_mask(n, i)
                print(f"press {i // n + 1},{i % n + 1} -> {format_board(n, state)}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the exit code."""
    ap = _build()
    a = ap.parse_args(argv)
    try:
        if a.cmd == "solve":
            return _solve(a)
        p = _select(ap, a)
        if a.cmd == "new":
            if a.json:
                print(json.dumps(_puzzle_dict(p), sort_keys=True))
            else:
                print(f"id {p.id}")
                print(f"par {p.par}")
                for row in format_board(p.size, p.state).split("/"):
                    print(row)
            return 0
        print(f"Puzzle {p.id}  par {p.par}")
        run_line_mode(Session(p), sys.stdin, sys.stdout, color=False)
        return 0
    except GlowGridError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

"""Glow Grid: a tiny Lights Out-style puzzle game with an exact GF(2) solver."""

from .board import format_board, parse_board, press, press_mask, presses_to_state
from .puzzles import Puzzle, daily_puzzle, new_puzzle, parse_puzzle_id
from .render import render_board
from .rng import SplitMix64
from .session import Session, rating
from .solver import hint_cell, is_solvable, min_solution, null_space, nullity, par, solutions

__version__ = "0.1.0"
version = __version__

__all__ = [
    "Puzzle",
    "Session",
    "SplitMix64",
    "daily_puzzle",
    "format_board",
    "hint_cell",
    "is_solvable",
    "min_solution",
    "new_puzzle",
    "null_space",
    "nullity",
    "par",
    "parse_board",
    "parse_puzzle_id",
    "press",
    "press_mask",
    "presses_to_state",
    "rating",
    "render_board",
    "solutions",
    "version",
]

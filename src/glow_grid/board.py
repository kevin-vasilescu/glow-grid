"""Bitboard mechanics and board string parsing."""

from __future__ import annotations

MIN_SIZE = 3
MAX_SIZE = 9


class GlowGridError(ValueError):
    """Raised for invalid user data (boards, sizes, ids, dates)."""


def check_size(n: int) -> int:
    """Validate a board size.

    Args:
        n: Board side length.

    Returns:
        The same size when it is within 3..9.

    Raises:
        GlowGridError: If the size is outside the allowed range.
    """
    if not MIN_SIZE <= n <= MAX_SIZE:
        raise GlowGridError(f"size {n} is not allowed; sizes {MIN_SIZE} to {MAX_SIZE} are supported")
    return n


def press_mask(n: int, i: int) -> int:
    """Return the bits toggled by pressing cell ``i`` on an ``n`` x ``n`` board."""
    r, c = divmod(i, n)
    mask = 1 << i
    if r > 0:
        mask |= 1 << (i - n)
    if r < n - 1:
        mask |= 1 << (i + n)
    if c > 0:
        mask |= 1 << (i - 1)
    if c < n - 1:
        mask |= 1 << (i + 1)
    return mask


def press(n: int, state: int, i: int) -> int:
    """Return ``state`` after pressing cell ``i``."""
    return state ^ press_mask(n, i)


def presses_to_state(n: int, x: int) -> int:
    """Return the board produced from all-off by pressing every set bit of ``x``."""
    state = 0
    i = 0
    while x:
        if x & 1:
            state ^= press_mask(n, i)
        x >>= 1
        i += 1
    return state


def parse_board(text: str) -> tuple[int, int]:
    """Parse a board string.

    Args:
        text: Characters ``#``/``1`` (lit) and ``.``/``0`` (off); ``/`` and whitespace are ignored.

    Returns:
        A ``(size, state)`` tuple.

    Raises:
        GlowGridError: If the text has illegal characters or a bad cell count.
    """
    state = 0
    count = 0
    for ch in text:
        if ch == "/" or ch.isspace():
            continue
        if ch in "#1":
            state |= 1 << count
        elif ch not in ".0":
            raise GlowGridError(f"illegal character {ch!r} in board")
        count += 1
    n = 0
    while n * n < count:
        n += 1
    if n * n != count or not MIN_SIZE <= n <= MAX_SIZE:
        raise GlowGridError(
            f"board has {count} cells; expected n*n cells with n from {MIN_SIZE} to {MAX_SIZE}"
        )
    return n, state


def format_board(n: int, state: int) -> str:
    """Return the canonical board string (rows joined by ``/``)."""
    rows = []
    for r in range(n):
        rows.append("".join("#" if state >> (r * n + c) & 1 else "." for c in range(n)))
    return "/".join(rows)

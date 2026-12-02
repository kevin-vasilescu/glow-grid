"""Exact GF(2) solver using Python ints as bit rows."""

from __future__ import annotations

from functools import lru_cache

from .board import press_mask


@lru_cache(maxsize=None)
def _system(n: int) -> tuple[tuple[tuple[int, int], ...], tuple[int, ...], tuple[int, ...]]:
    cells = n * n
    rows = [press_mask(n, i) | (1 << (cells + i)) for i in range(cells)]
    rank = 0
    pivot_cols: list[int] = []
    for col in range(cells):
        sel = next((r for r in range(rank, cells) if rows[r] >> col & 1), None)
        if sel is None:
            continue
        rows[rank], rows[sel] = rows[sel], rows[rank]
        for r in range(cells):
            if r != rank and rows[r] >> col & 1:
                rows[r] ^= rows[rank]
        pivot_cols.append(col)
        rank += 1
    pivots = tuple((pivot_cols[r], rows[r] >> cells) for r in range(rank))
    checks = tuple(rows[r] >> cells for r in range(rank, cells))
    pivot_set = set(pivot_cols)
    basis = []
    for f in range(cells):
        if f in pivot_set:
            continue
        vec = 1 << f
        for r, (pc, _) in enumerate(pivots):
            if rows[r] >> f & 1:
                vec |= 1 << pc
        basis.append(vec)
    return pivots, checks, tuple(basis)


def null_space(n: int) -> tuple[int, ...]:
    """Return the canonical basis of quiet patterns for size ``n``."""
    return _system(n)[2]


def nullity(n: int) -> int:
    """Return the dimension of the null space for size ``n``."""
    return len(null_space(n))


def is_solvable(n: int, s: int) -> bool:
    """Return whether board ``s`` can be turned all-off."""
    return all((c & s).bit_count() % 2 == 0 for c in _system(n)[1])


def _particular(n: int, s: int) -> int:
    x = 0
    for col, t in _system(n)[0]:
        if (t & s).bit_count() & 1:
            x |= 1 << col
    return x


def solutions(n: int, s: int) -> list[int]:
    """Return every solution of ``s`` sorted by (weight, value); empty if unsolvable."""
    if not is_solvable(n, s):
        return []
    sols = [_particular(n, s)]
    for v in null_space(n):
        sols += [x ^ v for x in sols]
    return sorted(sols, key=lambda x: (x.bit_count(), x))


def min_solution(n: int, s: int) -> int | None:
    """Return the lightest solution (smallest value on ties), or None."""
    sols = solutions(n, s)
    return sols[0] if sols else None


def par(n: int, s: int) -> int | None:
    """Return the minimum number of presses, or None if unsolvable."""
    m = min_solution(n, s)
    return None if m is None else m.bit_count()


def hint_cell(n: int, s: int) -> int | None:
    """Return the cell to press next, or None when solved or unsolvable."""
    m = min_solution(n, s)
    if not m:
        return None
    return (m & -m).bit_length() - 1

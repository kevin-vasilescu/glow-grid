"""SplitMix64 pseudo-random generator."""

from __future__ import annotations

MASK = (1 << 64) - 1


class SplitMix64:
    """Deterministic 64-bit generator that is stable across Python versions."""

    def __init__(self, seed: int) -> None:
        """Create a generator from ``seed`` (taken modulo 2**64)."""
        self.state = seed & MASK

    def next(self) -> int:
        """Return the next 64-bit output."""
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

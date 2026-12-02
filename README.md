# glow-grid

A tiny Lights Out-style puzzle game: play in your terminal, with daily puzzles, undo, exact-solver hints, and a par score.

This is an independent implementation of a well-known puzzle genre and is not affiliated with any commercial product.

## What is this?

An n x n grid of lights (n from 3 to 9). Pressing a cell toggles it and its up, down, left and right neighbours; edges do not wrap. Turn every light off. Par is the minimum possible number of presses, computed exactly with Gaussian elimination over GF(2).

## Install

```
pip install git+https://github.com/kevin-vasilescu/glow-grid.git
```

From source: `pip install -e ".[dev]"`. There are no runtime dependencies.

## Quickstart

```
glowgrid new --daily --date 2026-12-02
glowgrid solve ".../.#./..."
glowgrid solve "##.../#..../...../...../....." --all
glowgrid play --puzzle 5:normal:20261202
```

Real output (from running the tool):

```
$ glowgrid new --daily --date 2026-12-02
id 5:normal:20261202
par 6
##..#
..#.#
..###
#####
..##.

$ glowgrid solve ".../.#./..."
par 5
solution .#./###/.#.
press (row,col): 1,2 2,1 2,2 2,3 3,2
```

Boards use `#` for lit and `.` for off, rows separated by `/`.

## Play commands (line mode)

`R C` presses a cell (1-based), `u` undo, `reset`, `?` hint, `q` quit. Quitting prints the puzzle id so you can resume.

## CLI

| Command | Purpose |
|---|---|
| `glowgrid play` | Play; select with `--puzzle`, `--board`, `--daily [--date]`, or `--size/--difficulty/--seed` |
| `glowgrid new` | Print a puzzle (`--json` for JSON) |
| `glowgrid solve BOARD` | Par and minimum solution; `--all`, `--steps`, `--json`, `--file`, `-` for stdin |

Exit codes: 0 success (including UNSOLVABLE answers), 1 data error, 2 usage error.

## Python API

```python
from glow_grid import new_puzzle, Session
session = Session(new_puzzle(5, "normal", 20261202))
print(session.puzzle.par)
```

## Limitations

- Sizes 3 to 9 only; line mode only (no raw-key cursor UI, theory command or web export yet).
- Difficulty is set by scramble size, not by measured hardness.
- The daily puzzle uses UTC dates.

## Privacy

No network access, no telemetry, no files written.

## Roadmap

Raw-key terminal mode, `theory` command, browser export, local stats, a custom board editor.

## License

MIT

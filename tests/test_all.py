import datetime as dt
import io
import json

import pytest

from glow_grid import (
    Session,
    SplitMix64,
    daily_puzzle,
    format_board,
    hint_cell,
    is_solvable,
    min_solution,
    new_puzzle,
    null_space,
    nullity,
    par,
    parse_board,
    parse_puzzle_id,
    press_mask,
    presses_to_state,
    rating,
    render_board,
    solutions,
)
from glow_grid.board import GlowGridError
from glow_grid.cli import main
from glow_grid.puzzles import custom_puzzle
from glow_grid.render import ANSI_RE
from glow_grid.tui import run_line_mode

NL = chr(10)


def b(text):
    return parse_board(text)[1]


def test_press_masks():
    assert format_board(3, press_mask(3, 4)) == ".#./###/.#."
    assert format_board(3, press_mask(3, 0)) == "##./#../..."
    assert format_board(3, press_mask(3, 8)) == ".../..#/.##"
    assert format_board(5, press_mask(5, 0)) == "##.../#..../...../...../....."
    assert format_board(5, press_mask(5, 12)) == "...../..#../.###./..#../....."


def test_parse_variants_and_errors():
    assert parse_board("1 0 1" + NL + "010" + NL + "101") == (3, b("#.#/.#./#.#"))
    for bad in ["", "#.", "x" * 9, "#" * 4, "#" * 100, "..a......"]:
        with pytest.raises(GlowGridError):
            parse_board(bad)


def test_3x3_examples():
    cases = {
        ".../.../...": (0, ".../.../..."),
        ".#./###/.#.": (1, ".../.#./..."),
        ".../.#./...": (5, ".#./###/.#."),
        "###/###/###": (5, "#.#/.#./#.#"),
        "#.#/.#./#.#": (9, "###/###/###"),
    }
    for board, (p, sol) in cases.items():
        assert par(3, b(board)) == p
        assert format_board(3, min_solution(3, b(board))) == sol


def test_3x3_exhaustive_par_histogram():
    hist = [0] * 10
    for s in range(512):
        assert len(solutions(3, s)) == 1
        hist[par(3, s)] += 1
    assert hist == [1, 9, 36, 84, 126, 126, 84, 36, 9, 1]


def test_nullity_table():
    assert [nullity(n) for n in range(3, 10)] == [0, 4, 2, 0, 0, 0, 8]


def test_5x5_quiet_and_solutions():
    for v in null_space(5):
        assert presses_to_state(5, v) == 0
    s = b("##.../#..../...../...../.....")
    assert [x.bit_count() for x in solutions(5, s)] == [1, 11, 11, 17]
    assert not is_solvable(5, 1)
    assert is_solvable(5, b("...../...../..#../...../....."))


def test_4x4_exhaustive():
    solvable = 0
    for s in range(1 << 16):
        ok = is_solvable(4, s)
        if ok:
            solvable += 1
            assert all(presses_to_state(4, x) == s for x in solutions(4, s))
        assert ok == all((v & s).bit_count() % 2 == 0 for v in null_space(4))
    assert solvable == 4096


def test_orthogonality_5():
    for s in range(0, 1 << 25, 99991):
        assert is_solvable(5, s) == all((v & s).bit_count() % 2 == 0 for v in null_space(5))


def test_hint_following_finishes_in_par():
    for s in range(1, 1 << 16, 37):
        if not is_solvable(4, s):
            continue
        p, state, count = par(4, s), s, 0
        while state:
            state ^= press_mask(4, hint_cell(4, state))
            count += 1
        assert count == p


def test_splitmix64_seed0():
    r = SplitMix64(0)
    assert [r.next() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def reference_generate(n, k, seed):
    mask = (1 << 64) - 1
    st = seed

    def nxt():
        nonlocal st
        st = (st + 0x9E3779B97F4A7C15) & mask
        z = st
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
        return z ^ (z >> 31)

    for _ in range(1000):
        cells = list(range(n * n))
        for i in range(k):
            j = i + nxt() % (n * n - i)
            cells[i], cells[j] = cells[j], cells[i]
        state = 0
        for c in cells[:k]:
            state ^= press_mask(n, c)
        if state and par(n, state) >= 2:
            return state


@pytest.mark.parametrize(
    "pid,k",
    [("3:easy:1", 3), ("4:normal:7", 6), ("5:normal:20261202", 6), ("5:hard:42", 10), ("9:hard:99", 10)],
)
def test_generation_matches_reference(pid, k):
    n, d, seed = parse_puzzle_id(pid)
    p = new_puzzle(n, d, seed)
    assert p.state == reference_generate(n, k, seed)
    assert 2 <= p.par <= k
    assert presses_to_state(n, p.solution) == p.state
    assert new_puzzle(n, d, seed) == p


def test_ids():
    assert parse_puzzle_id("5:normal:20261202") == (5, "normal", 20261202)
    assert parse_puzzle_id("3:easy:0") == (3, "easy", 0)
    assert parse_puzzle_id("5:easy:007")[2] == 7
    for bad in ["2:easy:1", "10:easy:1", "5:medium:1", "5:Easy:1", "5:easy:-1", "5:easy:18446744073709551616", "5:easy:", ""]:
        with pytest.raises(GlowGridError):
            parse_puzzle_id(bad)
    assert parse_puzzle_id("5:easy:18446744073709551615")[2] == 2**64 - 1
    assert daily_puzzle(dt.date(2026, 12, 2)).id == "5:normal:20261202"


def test_generation_failure(monkeypatch):
    import glow_grid.puzzles as pz

    monkeypatch.setattr(pz, "presses_to_state", lambda n, x: 0)
    with pytest.raises(GlowGridError):
        new_puzzle(5, "easy", 1)


def test_custom_puzzle_rejections():
    with pytest.raises(GlowGridError):
        custom_puzzle(".........")
    with pytest.raises(GlowGridError):
        custom_puzzle("#" + "." * 24)


def test_rating_table():
    got = [rating(m, 5, h) for m, h in [(5, 0), (5, 1), (7, 0), (8, 0), (11, 0), (12, 0)]]
    assert got == ["PERFECT", "GREAT", "GREAT", "GOOD", "GOOD", "SOLVED"]
    assert rating(1, 1, 0) == "PERFECT"


def test_session_example():
    assert custom_puzzle(".#./###/.#.").par == 1
    s = Session(custom_puzzle(".../.#./..."))
    assert s.puzzle.par == 5
    assert s.hint() == 1 and s.hints == 1
    s.press(1)
    assert s.moves == 1 and s.hint() == 3
    s2 = Session(custom_puzzle(".../.#./..."))
    s2.press(0)
    s2.press(4)
    assert s2.undo() and s2.undo() and s2.moves == 0 and s2.undos == 2
    assert not s2.undo()
    s3 = Session(custom_puzzle(".../.#./..."))
    while not s3.solved:
        s3.press(s3.hint())
    assert s3.moves == 5 and s3.hints == 5 and s3.rating() == "GREAT"
    snap = (s3.state, s3.moves, s3.undos, s3.hints)
    assert not (s3.press(0) or s3.undo() or s3.reset()) and s3.hint() is None
    assert snap == (s3.state, s3.moves, s3.undos, s3.hints)
    assert s3.share_text() == NL.join(["Glow Grid custom", "par 5 moves 5 hints 5 GREAT", "...", ".#.", "..."])
    with pytest.raises(ValueError):
        Session(custom_puzzle(".../.#./...")).share_text()


def test_reset_keeps_counters():
    s = Session(new_puzzle(5, "normal", 1))
    s.press(0)
    s.hint()
    s.undo()
    s.press(1)
    assert s.reset() and s.moves == 0 and s.hints == 1 and s.undos == 1 and s.state == s.puzzle.state


def test_render():
    s = b(".#./###/.#.")
    assert render_board(3, s, cursor=4).split(NL)[1] == " O [O] O "
    assert render_board(3, s, hint=1).split(NL)[0] == " . <O> . "
    assert render_board(3, s, cursor=1, hint=1).split(NL)[0] == " . [O] . "
    colored = render_board(3, s, cursor=4, hint=0, color=True)
    assert ANSI_RE.sub("", colored) == render_board(3, s, cursor=4, hint=0)
    assert all(len(line) == 9 for line in render_board(3, s).split(NL))


def play(lines, board=".../.#./..."):
    out = io.StringIO()
    run_line_mode(Session(custom_puzzle(board)), io.StringIO(lines), out)
    return out.getvalue()


def test_line_mode():
    out = play(NL.join(["0 0", "9 1", "foo", "?", "q", ""]))
    assert "between 1 and 3" in out and "Unknown command" in out and "Hint: row 1, column 2" in out
    assert "Resume with puzzle custom" in out
    assert "Resume" in play("")
    solved = play(NL.join(["1 2", "2 1", "2 2", "2 3", "3 2", ""]))
    assert "Solved!" in solved and "Rating: PERFECT" in solved


def test_cli(capsys, monkeypatch):
    assert main(["solve", ".../.#./..."]) == 0
    assert "par 5" in capsys.readouterr().out
    assert main(["solve", "#" + "." * 24]) == 0
    assert "UNSOLVABLE" in capsys.readouterr().out
    assert main(["solve", "##.../#..../...../...../.....", "--all"]) == 0
    out = capsys.readouterr().out
    assert [ln.split()[1] for ln in out.splitlines() if ln.startswith("weight")] == ["1", "11", "11", "17"]
    assert main(["solve", ".#./###/.#.", "--steps", "--json"]) == 0
    assert main(["solve", ".#./###/.#.", "--steps"]) == 0
    capsys.readouterr()
    assert main(["new", "--puzzle", "5:normal:20261202", "--json"]) == 0
    a = json.loads(capsys.readouterr().out)
    assert main(["new", "--daily", "--date", "2026-12-02", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["board"] == a["board"]
    assert main(["solve", "abc"]) == 1
    assert main(["solve", "#" * 8]) == 1
    assert main(["new", "--daily", "--date", "bad"]) == 1
    for argv in (["new", "--daily", "--seed", "3"], ["new", "--date", "2026-01-01"], ["new", "--puzzle", "5:easy:1", "--size", "4"]):
        with pytest.raises(SystemExit) as e:
            main(argv)
        assert e.value.code == 2
    monkeypatch.setattr("sys.stdin", io.StringIO("q" + NL))
    assert main(["play", "--puzzle", "5:normal:20261202"]) == 0
    monkeypatch.setattr("sys.stdin", io.StringIO(".../.#./..." + NL))
    assert main(["solve", "-"]) == 0
    assert main(["new", "--size", "3", "--seed", "4"]) == 0

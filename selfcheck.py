"""Engine self-checks. Run inside the container:

    docker run --rm -v "$PWD:/workspace" sudoku python selfcheck.py

Verifies uniqueness, validity, solver correctness, and difficulty rating.
"""

import sys

from sudoku_engine import generate, count_solutions, is_valid, rate
from sudoku_engine.generator import DIFFICULTIES, _CLUE_TARGET
from sudoku_engine.solver import solve
from sudoku_engine.techniques import TIER_LEVELS, solvable_at

# Classic puzzle with a known unique solution (Wikipedia example).
_KNOWN = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]
_KNOWN_SOLUTION = [
    [5, 3, 4, 6, 7, 8, 9, 1, 2],
    [6, 7, 2, 1, 9, 5, 3, 4, 8],
    [1, 9, 8, 3, 4, 2, 5, 6, 7],
    [8, 5, 9, 7, 6, 1, 4, 2, 3],
    [4, 2, 6, 8, 5, 3, 7, 9, 1],
    [7, 1, 3, 9, 2, 4, 8, 5, 6],
    [9, 6, 1, 5, 3, 7, 2, 8, 4],
    [2, 8, 7, 4, 1, 9, 6, 3, 5],
    [3, 4, 5, 2, 8, 6, 1, 7, 9],
]


def _clue_count(grid):
    return sum(1 for r in range(9) for c in range(9) if grid[r][c] != 0)


def main() -> int:
    failures = []

    # 1. Solver correctness + uniqueness on the known puzzle.
    if solve(_KNOWN) != _KNOWN_SOLUTION:
        failures.append("solver did not reproduce the known solution")
    if count_solutions(_KNOWN) != 1:
        failures.append("known puzzle should have exactly one solution")
    print(f"[ok] known puzzle solved; rating = {rate(_KNOWN)}")

    # 2. Generate one puzzle per tier and check invariants.
    for difficulty in DIFFICULTIES:
        puzzle, solution, actual = generate(difficulty)
        clues = _clue_count(puzzle)
        lo, hi = _CLUE_TARGET[difficulty]
        problems = []
        if not is_valid(puzzle):
            problems.append("invalid puzzle")
        if count_solutions(puzzle) != 1:
            problems.append("not a unique solution")
        if solve(puzzle) != solution:
            problems.append("solver disagrees with stored solution")
        if actual != difficulty:
            problems.append(f"rated {actual}, requested {difficulty}")
        elif not lo <= clues <= hi:
            # Only meaningful when the tier was actually hit; a fallback puzzle
            # is allowed to sit outside its band.
            problems.append(f"clues {clues} outside target {lo}-{hi}")
        # A very_easy puzzle must be crackable with counting + cross-hatching
        # alone -- that is the whole promise of the tier, so assert it directly.
        if difficulty == "very_easy" and not solvable_at(puzzle, TIER_LEVELS["very_easy"]):
            problems.append("not solvable by counting/cross-hatching alone")
        status = "ok" if not problems else "FAIL"
        print(f"[{status}] {difficulty:9s} clues={clues:2d} rated={actual} "
              + (";".join(problems) if problems else ""))
        failures.extend(f"{difficulty}: {p}" for p in problems)

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print("  -", f)
        return 1
    print("\nAll self-checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

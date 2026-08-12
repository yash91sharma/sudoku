"""Puzzle generation: build a full solved grid, then dig holes while keeping a
unique solution and hitting the requested difficulty tier."""

import random
from typing import List, Optional, Tuple

from .solver import count_solutions
from .techniques import TIER_LEVELS, rate, solvable_at

Grid = List[List[int]]

DIFFICULTIES = ("very_easy", "easy", "medium", "hard")

# Target range for the number of *givens* (clues) per tier. These bias the
# hole-digging so the puzzle looks the part; the authoritative difficulty label
# always comes from `rate()` (technique-based), not from clue count.
#
# very_easy sits deliberately above the usual "easy" band (36-45 givens): around
# 46-52 clues is the beginner range, leaving ~30 blanks that fall out one at a
# time by counting and cross-hatching.
_CLUE_TARGET = {
    "very_easy": (46, 52),
    "easy": (36, 45),
    "medium": (30, 35),
    "hard": (24, 29),
}

# Tiers whose puzzles must be *verified* solvable at their own level while
# digging, rather than dug freely and rated afterwards. For very_easy the
# constraint is tight enough that random digging would rarely land on it.
_DIG_GUARD = {"very_easy": TIER_LEVELS["very_easy"]}


def _fill(grid: Grid) -> bool:
    """Randomized backtracking fill of a complete valid grid."""
    for r in range(9):
        for c in range(9):
            if grid[r][c] == 0:
                nums = list(range(1, 10))
                random.shuffle(nums)
                for v in nums:
                    if _safe(grid, r, c, v):
                        grid[r][c] = v
                        if _fill(grid):
                            return True
                        grid[r][c] = 0
                return False
    return True


def _safe(grid: Grid, row: int, col: int, val: int) -> bool:
    for i in range(9):
        if grid[row][i] == val or grid[i][col] == val:
            return False
    br, bc = 3 * (row // 3), 3 * (col // 3)
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if grid[r][c] == val:
                return False
    return True


def generate_full() -> Grid:
    """Return a random, fully solved 9x9 grid."""
    grid = [[0] * 9 for _ in range(9)]
    _fill(grid)
    return grid


def _dig(full: Grid, difficulty: str) -> Grid:
    """Remove clues from a solved grid, keeping a unique solution and aiming for
    the clue target of the tier. Uses 180-degree symmetry for the easier tiers.

    For tiers listed in `_DIG_GUARD` a removal is also rejected unless the
    puzzle still solves with that tier's technique set, so the dug puzzle is
    guaranteed to rate at the tier rather than merely tend towards it.
    """
    puzzle = [row[:] for row in full]
    symmetric = difficulty in ("very_easy", "easy", "medium")
    lo, _hi = _CLUE_TARGET[difficulty]
    min_clues = lo
    guard_level = _DIG_GUARD.get(difficulty)

    positions = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(positions)

    clues = 81
    for (r, c) in positions:
        if clues <= min_clues:
            break
        if puzzle[r][c] == 0:
            continue
        # Symmetric partner (180-degree rotation).
        pr, pc = 8 - r, 8 - c
        removing = [(r, c)]
        if symmetric and (pr, pc) != (r, c) and puzzle[pr][pc] != 0:
            removing.append((pr, pc))
        if clues - len(removing) < min_clues:
            continue  # a symmetric pair here would undershoot the clue floor

        backup = [(rr, cc, puzzle[rr][cc]) for (rr, cc) in removing]
        for (rr, cc) in removing:
            puzzle[rr][cc] = 0

        keep = count_solutions(puzzle, cap=2) == 1
        if keep and guard_level is not None:
            keep = solvable_at(puzzle, guard_level)

        if keep:
            clues -= len(removing)
        else:
            for (rr, cc, val) in backup:
                puzzle[rr][cc] = val
    return puzzle


def generate(difficulty: str, max_attempts: int = 300) -> Tuple[Grid, Grid, str]:
    """Generate a puzzle matching `difficulty`.

    Returns (puzzle, solution, actual_difficulty). Loops until a dug puzzle rates
    at the requested tier; if the attempt budget is exhausted it returns the best
    candidate whose rating is closest, so the caller never hangs.
    """
    difficulty = difficulty.lower()
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"difficulty must be one of {DIFFICULTIES}")

    rank = {name: i for i, name in enumerate(DIFFICULTIES)}
    target_rank = rank[difficulty]
    best: Optional[Tuple[Grid, Grid, str]] = None
    best_gap = 99

    for _ in range(max_attempts):
        full = generate_full()
        puzzle = _dig(full, difficulty)
        actual = rate(puzzle)
        if actual is None:
            continue  # needs guessing -> unusable
        if actual == difficulty:
            return puzzle, full, actual
        gap = abs(rank[actual] - target_rank)
        if gap < best_gap:
            best_gap = gap
            best = (puzzle, full, actual)

    if best is not None:
        return best
    # Extremely unlikely fallback: a trivially-dug puzzle.
    full = generate_full()
    puzzle = _dig(full, difficulty)
    return puzzle, full, rate(puzzle) or difficulty

"""Backtracking solver, solution counter (for uniqueness), and validity checks.

A grid is a 9x9 list of lists of ints, where 0 means an empty cell.
"""

from typing import List, Optional

Grid = List[List[int]]

# Precomputed peers would speed things up, but the plain backtracker is fast
# enough for 9x9 and keeps the code simple.


def _find_empty(grid: Grid) -> Optional[tuple]:
    """Return (row, col) of the empty cell with the fewest candidates, or None.

    Using the most-constrained cell (MRV heuristic) makes both solving and
    solution-counting dramatically faster than scanning left-to-right.
    """
    best = None
    best_count = 10
    for r in range(9):
        for c in range(9):
            if grid[r][c] == 0:
                count = sum(1 for v in range(1, 10) if _can_place(grid, r, c, v))
                if count < best_count:
                    best_count = count
                    best = (r, c)
                    if count <= 1:
                        return best
    return best


def _can_place(grid: Grid, row: int, col: int, val: int) -> bool:
    """True if `val` can go in (row, col) without violating Sudoku rules."""
    for i in range(9):
        if grid[row][i] == val or grid[i][col] == val:
            return False
    br, bc = 3 * (row // 3), 3 * (col // 3)
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if grid[r][c] == val:
                return False
    return True


def solve(grid: Grid) -> Optional[Grid]:
    """Return a solved copy of `grid`, or None if unsolvable. Input untouched."""
    work = [row[:] for row in grid]
    if _solve_in_place(work):
        return work
    return None


def _solve_in_place(grid: Grid) -> bool:
    cell = _find_empty(grid)
    if cell is None:
        return True  # no empties -> solved
    r, c = cell
    for v in range(1, 10):
        if _can_place(grid, r, c, v):
            grid[r][c] = v
            if _solve_in_place(grid):
                return True
            grid[r][c] = 0
    return False


def count_solutions(grid: Grid, cap: int = 2) -> int:
    """Count solutions, stopping early once `cap` is reached.

    A puzzle is uniquely solvable iff this returns exactly 1. We never need to
    enumerate beyond 2, so the default cap keeps this cheap.
    """
    work = [row[:] for row in grid]
    return _count_in_place(work, cap)


def _count_in_place(grid: Grid, cap: int) -> int:
    cell = _find_empty(grid)
    if cell is None:
        return 1  # complete grid found
    r, c = cell
    total = 0
    for v in range(1, 10):
        if _can_place(grid, r, c, v):
            grid[r][c] = v
            total += _count_in_place(grid, cap)
            grid[r][c] = 0
            if total >= cap:
                return total
    return total


def is_valid(grid: Grid) -> bool:
    """True if the (possibly partial) grid has no duplicate in any row/col/box."""
    for i in range(9):
        row_vals = [grid[i][c] for c in range(9) if grid[i][c] != 0]
        col_vals = [grid[r][i] for r in range(9) if grid[r][i] != 0]
        if len(row_vals) != len(set(row_vals)):
            return False
        if len(col_vals) != len(set(col_vals)):
            return False
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            box = [
                grid[r][c]
                for r in range(br, br + 3)
                for c in range(bc, bc + 3)
                if grid[r][c] != 0
            ]
            if len(box) != len(set(box)):
                return False
    return True


def is_complete(grid: Grid) -> bool:
    """True if the grid is fully filled and valid."""
    return all(grid[r][c] != 0 for r in range(9) for c in range(9)) and is_valid(grid)

"""Human-style logical solver used to rate puzzle difficulty.

Difficulty is defined by the *hardest human technique required* to solve a
puzzle by pure logic (no guessing), grouped into four tiers:

    very_easy -> Naked Single, Hidden Single *in a box* only (cross-hatching)
    easy      -> the above, plus Hidden Single in a row or column
    medium    -> Naked/Hidden Pairs & Triples, Pointing Pairs, Box/Line Reduction
    hard      -> Naked Quad, X-Wing, Y-Wing (XY-Wing), Swordfish

The very_easy / easy split is where a beginner (a child, a parent learning the
game) actually feels a difference. A very_easy puzzle needs only the two moves
you can make by looking at the grid and counting:

  * Naked Single   - one empty cell, and its row/column/box between them already
                     use eight of the nine digits, so the ninth goes there.
  * Hidden Single in a box - "cross-hatching": pick a digit, strike out the rows
                     and columns of a box that already contain it, and if one
                     cell is left in that box, the digit goes there.

Hidden singles in a *row or column* are deliberately held back to `easy`: they
need scanning across the whole grid rather than within one box, which is the
first real step up for a new solver. "Full house" (the last empty cell in a
unit) is not listed separately because it is a trivial special case of both
techniques above.

`rate(grid)` returns the tier name, or None if the puzzle cannot be cracked by
this technique set (i.e. it would require guessing / trial-and-error, which we
treat as "too hard" and reject during generation).
"""

from itertools import combinations
from typing import List, Optional

Grid = List[List[int]]


# --- Units and peers -------------------------------------------------------

def _build_units():
    units = []
    for r in range(9):
        units.append([(r, c) for c in range(9)])          # rows
    for c in range(9):
        units.append([(r, c) for r in range(9)])          # cols
    for br in (0, 3, 6):
        for bc in (0, 3, 6):
            units.append([(br + dr, bc + dc) for dr in range(3) for dc in range(3)])
    return units


UNITS = _build_units()
ROW_UNITS = UNITS[0:9]
COL_UNITS = UNITS[9:18]
BOX_UNITS = UNITS[18:27]

PEERS = {}
for _r in range(9):
    for _c in range(9):
        _s = set()
        for _u in UNITS:
            if (_r, _c) in _u:
                _s.update(_u)
        _s.discard((_r, _c))
        PEERS[(_r, _c)] = _s


class State:
    """Mutable solving state: known values plus candidate sets for empty cells."""

    def __init__(self, grid: Grid):
        self.values = [row[:] for row in grid]
        self.cands = [[set() for _ in range(9)] for _ in range(9)]
        for r in range(9):
            for c in range(9):
                if self.values[r][c] == 0:
                    used = {self.values[pr][pc] for (pr, pc) in PEERS[(r, c)]}
                    self.cands[r][c] = set(range(1, 10)) - used

    def place(self, r: int, c: int, v: int) -> None:
        self.values[r][c] = v
        self.cands[r][c] = set()
        for (pr, pc) in PEERS[(r, c)]:
            self.cands[pr][pc].discard(v)

    def solved(self) -> bool:
        return all(self.values[r][c] != 0 for r in range(9) for c in range(9))

    def contradiction(self) -> bool:
        return any(
            self.values[r][c] == 0 and not self.cands[r][c]
            for r in range(9)
            for c in range(9)
        )


# --- Techniques ------------------------------------------------------------
# Each returns True if it changed the state (placed a value or removed a candidate).

def naked_single(st: State) -> bool:
    for r in range(9):
        for c in range(9):
            if st.values[r][c] == 0 and len(st.cands[r][c]) == 1:
                st.place(r, c, next(iter(st.cands[r][c])))
                return True
    return False


def _hidden_single(st: State, units) -> bool:
    for unit in units:
        for v in range(1, 10):
            cells = [(r, c) for (r, c) in unit if v in st.cands[r][c]]
            if len(cells) == 1:
                r, c = cells[0]
                st.place(r, c, v)
                return True
    return False


def hidden_single_box(st: State) -> bool:
    """Cross-hatching: a digit that fits only one cell of a 3x3 box."""
    return _hidden_single(st, BOX_UNITS)


def hidden_single_line(st: State) -> bool:
    """A digit that fits only one cell of a row or column."""
    return _hidden_single(st, ROW_UNITS + COL_UNITS)


def _naked_subset(st: State, size: int) -> bool:
    for unit in UNITS:
        empty = [(r, c) for (r, c) in unit if st.values[r][c] == 0]
        if len(empty) <= size:
            continue
        for combo in combinations(empty, size):
            union = set()
            for (r, c) in combo:
                union |= st.cands[r][c]
            if len(union) == size:
                changed = False
                for (r, c) in empty:
                    if (r, c) in combo:
                        continue
                    overlap = st.cands[r][c] & union
                    if overlap:
                        st.cands[r][c] -= union
                        changed = True
                if changed:
                    return True
    return False


def _hidden_subset(st: State, size: int) -> bool:
    for unit in UNITS:
        present = {}
        for v in range(1, 10):
            cells = [(r, c) for (r, c) in unit if v in st.cands[r][c]]
            if 1 <= len(cells) <= size:
                present[v] = cells
        for combo in combinations(present.keys(), size):
            cells_union = set()
            for v in combo:
                cells_union.update(present[v])
            if len(cells_union) == size:
                combo_set = set(combo)
                changed = False
                for (r, c) in cells_union:
                    extra = st.cands[r][c] - combo_set
                    if extra:
                        st.cands[r][c] &= combo_set
                        changed = True
                if changed:
                    return True
    return False


def naked_pair(st):   return _naked_subset(st, 2)
def naked_triple(st): return _naked_subset(st, 3)
def naked_quad(st):   return _naked_subset(st, 4)
def hidden_pair(st):  return _hidden_subset(st, 2)
def hidden_triple(st): return _hidden_subset(st, 3)


def pointing(st: State) -> bool:
    """Box -> line: a candidate confined to one row/col of a box is removed
    from the rest of that row/col."""
    for box in BOX_UNITS:
        for v in range(1, 10):
            cells = [(r, c) for (r, c) in box if v in st.cands[r][c]]
            if len(cells) < 2:
                continue
            rows = {r for r, _ in cells}
            cols = {c for _, c in cells}
            if len(rows) == 1:
                r = next(iter(rows))
                if _eliminate(st, v, [(r, c) for c in range(9) if (r, c) not in box]):
                    return True
            if len(cols) == 1:
                c = next(iter(cols))
                if _eliminate(st, v, [(r, c) for r in range(9) if (r, c) not in box]):
                    return True
    return False


def box_line(st: State) -> bool:
    """Line -> box: a candidate confined to one box within a row/col is removed
    from the rest of that box."""
    for unit in ROW_UNITS + COL_UNITS:
        for v in range(1, 10):
            cells = [(r, c) for (r, c) in unit if v in st.cands[r][c]]
            if len(cells) < 2:
                continue
            boxes = {(r // 3, c // 3) for r, c in cells}
            if len(boxes) == 1:
                br, bc = next(iter(boxes))
                box = [(br * 3 + dr, bc * 3 + dc) for dr in range(3) for dc in range(3)]
                targets = [cell for cell in box if cell not in unit]
                if _eliminate(st, v, targets):
                    return True
    return False


def x_wing(st: State) -> bool:
    for v in range(1, 10):
        # Row-based: two rows where v sits in exactly the same two columns.
        lines = {}
        for r in range(9):
            cols = [c for c in range(9) if v in st.cands[r][c]]
            if len(cols) == 2:
                lines[r] = frozenset(cols)
        for r1, r2 in combinations(lines, 2):
            if lines[r1] == lines[r2]:
                c1, c2 = lines[r1]
                targets = [(r, c) for r in range(9) if r not in (r1, r2) for c in (c1, c2)]
                if _eliminate(st, v, targets):
                    return True
        # Column-based.
        lines = {}
        for c in range(9):
            rows = [r for r in range(9) if v in st.cands[r][c]]
            if len(rows) == 2:
                lines[c] = frozenset(rows)
        for cc1, cc2 in combinations(lines, 2):
            if lines[cc1] == lines[cc2]:
                r1, r2 = lines[cc1]
                targets = [(r, c) for c in range(9) if c not in (cc1, cc2) for r in (r1, r2)]
                if _eliminate(st, v, targets):
                    return True
    return False


def swordfish(st: State) -> bool:
    for v in range(1, 10):
        # Row-based: three rows whose v-columns together span exactly 3 columns.
        lines = {}
        for r in range(9):
            cols = [c for c in range(9) if v in st.cands[r][c]]
            if 2 <= len(cols) <= 3:
                lines[r] = set(cols)
        for combo in combinations(lines, 3):
            union = set()
            for r in combo:
                union |= lines[r]
            if len(union) == 3:
                targets = [(r, c) for r in range(9) if r not in combo for c in union]
                if _eliminate(st, v, targets):
                    return True
        # Column-based.
        lines = {}
        for c in range(9):
            rows = [r for r in range(9) if v in st.cands[r][c]]
            if 2 <= len(rows) <= 3:
                lines[c] = set(rows)
        for combo in combinations(lines, 3):
            union = set()
            for c in combo:
                union |= lines[c]
            if len(union) == 3:
                targets = [(r, c) for c in combo for r in union]
                if _eliminate(st, v, targets):
                    return True
    return False


def y_wing(st: State) -> bool:
    """XY-Wing: pivot {x,y}, pincers {x,z} and {y,z} each seeing the pivot;
    eliminate z from cells that see both pincers."""
    bivalue = [
        (r, c)
        for r in range(9)
        for c in range(9)
        if st.values[r][c] == 0 and len(st.cands[r][c]) == 2
    ]
    biv_set = set(bivalue)
    for pivot in bivalue:
        pcands = st.cands[pivot[0]][pivot[1]]
        pincers = [cell for cell in PEERS[pivot] if cell in biv_set]
        for p1, p2 in combinations(pincers, 2):
            c1 = st.cands[p1[0]][p1[1]]
            c2 = st.cands[p2[0]][p2[1]]
            common = c1 & c2
            if len(common) != 1:
                continue
            z = next(iter(common))
            a = c1 - {z}
            b = c2 - {z}
            if len(a) == 1 and len(b) == 1:
                a, b = next(iter(a)), next(iter(b))
                if a != b and {a, b} == pcands and z not in pcands:
                    targets = [
                        cell
                        for cell in (PEERS[p1] & PEERS[p2])
                        if cell != pivot and z in st.cands[cell[0]][cell[1]]
                    ]
                    if _eliminate(st, z, targets):
                        return True
    return False


def _eliminate(st: State, v: int, cells) -> bool:
    changed = False
    for (r, c) in cells:
        if v in st.cands[r][c]:
            st.cands[r][c].discard(v)
            changed = True
    return changed


# Techniques grouped by tier, easiest first. The solver always applies the
# easiest technique that makes progress, then restarts, so the "hardest tier
# touched" reflects the genuine difficulty.
TIERS = [
    (1, [naked_single, hidden_single_box]),
    (2, [hidden_single_line]),
    (3, [naked_pair, hidden_pair, pointing, box_line, naked_triple, hidden_triple]),
    (4, [naked_quad, x_wing, y_wing, swordfish]),
]

TIER_NAMES = {1: "very_easy", 2: "easy", 3: "medium", 4: "hard"}
TIER_LEVELS = {name: level for level, name in TIER_NAMES.items()}


def _solve_logical(grid: Grid, max_level: int):
    """Solve using only techniques up to `max_level`. Returns (solved, state)."""
    st = State(grid)
    ordered = [fn for lvl, fns in TIERS if lvl <= max_level for fn in fns]
    while not st.solved():
        if st.contradiction():
            return False, st
        for fn in ordered:
            if fn(st):
                break
        else:
            return False, st  # stuck
    return True, st


def solvable_at(grid: Grid, level: int) -> bool:
    """True if `grid` solves by logic using only techniques up to `level`."""
    solved, _ = _solve_logical(grid, level)
    return solved


def rate(grid: Grid) -> Optional[str]:
    """Return the minimal difficulty tier that fully solves the puzzle by logic,
    or None if it needs techniques beyond `hard` (i.e. guessing)."""
    for level, _fns in TIERS:
        if solvable_at(grid, level):
            return TIER_NAMES[level]
    return None

"""Render a Sudoku puzzle to a letter-sized, puzzle-only PDF.

Design constraints (from the user):
  * US Letter, portrait, a single centered grid, nothing else on the page.
  * No background fills. Ink is spread across the printer's plain-paper inks
    using only gridlines and digits:
        - thin cell lines .......... gray
        - thick 3x3 / outer lines .. cycle Cyan / Magenta / Yellow
        - given digits ............. cycle Black / Cyan / Magenta per 3x3 box
    Net inks exercised on plain paper: Black, Cyan, Magenta, Yellow, Gray.

Colors are defined in CMYK so the print driver maps them to the intended ink
channels as directly as possible.
"""

import os
from datetime import datetime
from typing import List

from reportlab.lib.colors import CMYKColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

Grid = List[List[int]]

# Pure single-channel inks (plus a neutral gray) for maximum per-ink coverage.
CYAN = CMYKColor(1, 0, 0, 0)
MAGENTA = CMYKColor(0, 1, 0, 0)
YELLOW = CMYKColor(0, 0, 1, 0)
BLACK = CMYKColor(0, 0, 0, 1)
GRAY = CMYKColor(0, 0, 0, 0.65)   # darker so the thin gridlines are clearly visible

THICK_CYCLE = [CYAN, MAGENTA, YELLOW]
DIGIT_CYCLE = [BLACK, CYAN, MAGENTA]

PAGE_W, PAGE_H = letter          # 612 x 792 points
GRID = 7 * 72                    # 7-inch grid
CELL = GRID / 9.0
X0 = (PAGE_W - GRID) / 2.0
Y0 = (PAGE_H - GRID) / 2.0       # centered vertically too

THIN_W = 1.0
THICK_W = 3.0
FONT = "Helvetica-Bold"
FONT_SIZE = CELL * 0.55


def _draw_grid_lines(c: canvas.Canvas) -> None:
    # Thin interior lines first (gray), so thick colored lines sit on top.
    c.setStrokeColor(GRAY)
    c.setLineWidth(THIN_W)
    for i in range(10):
        if i % 3 == 0:
            continue  # drawn as thick lines below
        x = X0 + i * CELL
        y = Y0 + i * CELL
        c.line(x, Y0, x, Y0 + GRID)          # vertical
        c.line(X0, y, X0 + GRID, y)          # horizontal

    # Thick lines: box separators and outer border, cycling C/M/Y.
    c.setLineWidth(THICK_W)
    for idx, i in enumerate((0, 3, 6, 9)):
        x = X0 + i * CELL
        c.setStrokeColor(THICK_CYCLE[idx % len(THICK_CYCLE)])
        c.line(x, Y0, x, Y0 + GRID)          # vertical thick line
    for idx, i in enumerate((0, 3, 6, 9)):
        y = Y0 + i * CELL
        c.setStrokeColor(THICK_CYCLE[(idx + 1) % len(THICK_CYCLE)])
        c.line(X0, y, X0 + GRID, y)          # horizontal thick line


def _draw_digits(c: canvas.Canvas, grid: Grid) -> None:
    c.setFont(FONT, FONT_SIZE)
    for r in range(9):
        for c_ in range(9):
            v = grid[r][c_]
            if v == 0:
                continue
            box_index = (r // 3) * 3 + (c_ // 3)
            c.setFillColor(DIGIT_CYCLE[box_index % len(DIGIT_CYCLE)])
            # Cell center; rows drawn top-down, PDF origin is bottom-left.
            cx = X0 + c_ * CELL + CELL / 2.0
            cy = Y0 + (8 - r) * CELL + CELL / 2.0
            c.drawCentredString(cx, cy - FONT_SIZE * 0.35, str(v))


def render_pdf(grid: Grid, difficulty: str, out_dir: str) -> str:
    """Write the puzzle to a PDF in `out_dir`; return the file path."""
    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    filename = f"sudoku_{difficulty}_{stamp}.pdf"
    path = os.path.join(out_dir, filename)

    c = canvas.Canvas(path, pagesize=letter)
    c.setTitle(f"Sudoku ({difficulty})")
    _draw_grid_lines(c)
    _draw_digits(c, grid)
    c.showPage()
    c.save()
    return path

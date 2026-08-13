"""Sudoku engine: generation, solving, difficulty rating, and PDF rendering."""

from .generator import generate
from .solver import solve, count_solutions, is_valid
from .techniques import rate
from .pdf import render_pdf_bytes

__all__ = ["generate", "solve", "count_solutions", "is_valid", "rate", "render_pdf_bytes"]

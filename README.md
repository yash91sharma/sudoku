# Sudoku Generator

Generates real-difficulty (easy/medium/hard) Sudoku puzzles with a unique solution and
saves each as a US-Letter, puzzle-only PDF in this directory — colored to exercise the
Epson ET-8550's plain-paper inks. Runs entirely in a dev container.

**Run:** in VS Code, *Reopen in Container* → open http://localhost:5000 → pick difficulty → Generate.
Or headless:

```bash
docker build -t sudoku -f .devcontainer/Dockerfile . && docker run --rm -p 5000:5000 -v "$PWD:/workspace" sudoku
```

**Test:** `docker run --rm -v "$PWD:/workspace" sudoku python selfcheck.py`

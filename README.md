# Sudoku Generator

Generates a real-difficulty Sudoku puzzle with a unique solution and renders it as a US-Letter, puzzle-only PDF, entirely in memory — the server never writes the PDF to disk. The PDF streams straight to your browser, where you pick where to save it.

## Difficulty

The tier is decided by the *hardest technique a human needs* to finish the puzzle by pure logic — never by clue count alone. The clue counts below are the targets the generator digs towards.

| Tier | Givens | Hardest technique required |
| --- | --- | --- |
| **Very Easy** | 46–52 | Naked single, and hidden single **within a box** (cross-hatching) |
| Easy | 36–45 | Hidden single in a row or column |
| Medium | 30–35 | Naked/hidden pairs & triples, pointing pairs, box/line reduction |
| Hard | 24–29 | Naked quad, X-Wing, Y-Wing, Swordfish |

**Very Easy** is aimed at beginners, kids and parents learning alongside them. Every blank falls out by counting and cross-checking: either a cell whose row, column and box already use eight digits, or a digit that fits only one cell of a 3×3 box. Hidden singles in rows and columns — which need scanning the full grid rather than one box — are deliberately held back to Easy, since that is the first genuine step up. Generation *verifies* this: a clue is only removed if the puzzle still solves with that two-technique set, so the promise holds for every puzzle rather than on average.

Pick a **style** too:

- **Color** — gridlines cycle Cyan/Magenta/Yellow and digits cycle Black/Cyan/Magenta.
- **Black & White** — pure black (black digits and gridlines).

## Run on a server (docker-compose)

**1. Build the image** from the root:

```bash
docker build -t sudoku:latest .
```

**2. Serve it** with a `docker-compose.yml`:

```yaml
services:
  sudoku:
    image: sudoku:latest
    container_name: sudoku
    ports:
      - "5000:5000"
    restart: unless-stopped
```

Then open `http://<server>:5000`. Each generated PDF is built in memory and streamed directly to the browser — nothing is ever written to disk on the server, so there's no volume to mount and no cleanup to do.

## Test

```bash
docker run --rm sudoku:latest python selfcheck.py
```

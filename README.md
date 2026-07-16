# Sudoku Generator

Generates real-difficulty (easy/medium/hard) Sudoku puzzle with a unique solution and save as a US-Letter, puzzle-only PDF. Pick a **style** too:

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
    volumes:
      # Persist generated PDFs on the host so they survive restarts.
      - ./generated:/data
    restart: unless-stopped
```

Then open `http://<server>:5000`. Generated PDFs are baked to `./generated/` on the host.

## Test

```bash
docker run --rm sudoku:latest python selfcheck.py
```

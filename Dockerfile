# Production image for the Sudoku generator. Code is baked in (no bind mount),
# so it can be built once and run anywhere via docker-compose.
#
# Alpine base keeps this small: all deps install from prebuilt musl wheels, so
# no compiler is needed. pip/setuptools are purged after install to trim more.
FROM python:3.12-alpine

WORKDIR /app

# Install deps first for better layer caching, then remove pip tooling and
# bytecode caches we don't need at runtime.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip setuptools 2>/dev/null || true \
    && find /usr/local/lib/python3.12 -name '__pycache__' -type d -prune -exec rm -rf {} +

# App code.
COPY app.py selfcheck.py ./
COPY sudoku_engine ./sudoku_engine
COPY templates ./templates

# Generated PDFs land here; mount a volume at /data to persist them.
ENV OUTPUT_DIR=/data
RUN mkdir -p /data

EXPOSE 5000

# Lightweight production server. A couple of workers/threads is plenty for a
# single-user home-lab app; the timeout covers slower "hard" puzzle solves.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "2", \
     "--timeout", "120", "app:app"]

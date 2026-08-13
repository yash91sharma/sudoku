# Stable base with guaranteed Flask/reportlab wheels.
FROM python:3.12-slim

WORKDIR /workspace

# The slim base has no git; the workspace is a bind-mounted repo, so we want it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first for better layer caching.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

EXPOSE 5000

# Default: run the web UI. PDFs are generated in memory and streamed to the
# browser, so nothing is written into the bind-mounted workspace.
CMD ["python", "app.py"]

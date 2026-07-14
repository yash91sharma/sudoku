# Stable base with guaranteed Flask/reportlab wheels.
FROM python:3.12-slim

WORKDIR /workspace

# Install Python deps first for better layer caching.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

EXPOSE 5000

# Default: run the web UI. The workspace is bind-mounted at run time, so
# generated PDFs land in the project directory on the host.
CMD ["python", "app.py"]

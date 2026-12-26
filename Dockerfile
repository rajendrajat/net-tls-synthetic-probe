FROM python:3.12-slim

# Flush print() logs immediately so `docker logs` shows real-time output
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Copy and install dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and default targets config
COPY probe.py exporter.py targets.yml ./

# Run as non-root user for container security
RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/metrics', timeout=3)" || exit 1

ENTRYPOINT ["python", "exporter.py"]

# backend/Dockerfile for a liberated Emergent FastAPI app. Build context: ./backend
# Python 3.13 is a safe default for exported pins; move to 3.14 once the requirements resolve there.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

# curl for the healthcheck; add system packages recorded from .emergent/system_deps.txt here.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/app
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# Uploads live on a volume (UPLOAD_DIR), not in the image (gotcha E16).
RUN useradd --create-home --uid 1000 appuser \
 && mkdir -p /data/uploads \
 && chown -R appuser:appuser /srv/app /data/uploads
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://localhost:8000/api/health || exit 1

# One port everywhere (gotcha E15). --proxy-headers so client IPs come from Caddy.
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers", "--forwarded-allow-ips", "*"]

FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONPATH=/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY sensors/discovery/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sensors/__init__.py ./sensors/__init__.py
COPY sensors/discovery/ ./sensors/discovery/
COPY knowledge/ ./knowledge/

EXPOSE 8083

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8083/healthz || exit 1

CMD ["uvicorn", "sensors.discovery.main:app", "--host", "0.0.0.0", "--port", "8083"]


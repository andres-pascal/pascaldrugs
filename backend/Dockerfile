FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PASCAL_ENABLE_LIVE_APIS=false \
    PASCAL_ENABLE_CIMA_BARCODE_LOOKUP=true \
    PASCAL_SQLITE_PATH=/app/data/pascal_cache.db

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY seed ./seed
COPY clinical_governance_v100.json ./
COPY pyproject.toml ./
RUN mkdir -p /app/data && adduser --disabled-password --gecos "" appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=45s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/ready')" || exit 1

CMD ["sh", "-c", "python scripts/bootstrap_cube.py && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log --proxy-headers --forwarded-allow-ips=172.16.0.0/12,10.0.0.0/8,127.0.0.1"]

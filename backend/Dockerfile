FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Create dedicated non-root system account (UID/GID 10001) so container compromise cannot gain root
RUN groupadd -g 10001 appuser && \
    useradd -u 10001 -g appuser -s /usr/sbin/nologin -M appuser

# Install build tools temporarily, install Python dependencies, then purge compilers from runtime image
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY --chown=appuser:appuser . .

# Enforce private permissions (0700) on user data, backups, and biometric uploads
RUN mkdir -p /app/data /app/data/backups /app/uploads && \
    chown -R appuser:appuser /app/data /app/uploads && \
    chmod 700 /app/data /app/data/backups /app/uploads

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers", "--forwarded-allow-ips", "*"]

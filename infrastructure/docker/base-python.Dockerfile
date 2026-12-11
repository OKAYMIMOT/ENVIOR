FROM python:3.12-slim-bookworm

WORKDIR /app
RUN apt-get update && \
    apt-get upgrade -y --no-install-recommends && \
    rm -rf /var/lib/apt/lists/* && \
    pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir fastapi uvicorn pydantic pyyaml && \
    useradd -m appuser && \
    chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

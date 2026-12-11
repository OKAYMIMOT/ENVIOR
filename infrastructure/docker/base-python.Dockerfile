FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn pydantic pyyaml && \
    useradd -m appuser && \
    chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

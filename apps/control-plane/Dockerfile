FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY packages ./packages
COPY workers ./workers
COPY apps/control-plane ./apps/control-plane
COPY templates ./templates

RUN pip install --no-cache-dir . uvicorn boto3 && \
    useradd -m appuser && \
    chown -R appuser:appuser /app

USER appuser
ENV PYTHONPATH=/app:/app/apps/control-plane
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

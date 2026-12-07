FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir fastapi uvicorn[standard] sqlalchemy psycopg[binary] alembic pydantic

COPY apps/control-plane /app/apps/control-plane
WORKDIR /app/apps/control-plane

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

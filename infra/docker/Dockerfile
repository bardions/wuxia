FROM python:3.12-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY src/ ./src/
COPY pyproject.toml .
RUN pip install --no-cache-dir -e ".[prod]"

COPY alembic/ ./alembic/
COPY alembic.ini .

# Migrations run in a dedicated Container Apps job. API containers only serve traffic.
CMD ["uvicorn", "wuxia.main:app", "--host", "0.0.0.0", "--port", "8000"]

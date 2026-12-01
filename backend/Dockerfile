FROM python:3.12-slim

# uv installs the exact versions from uv.lock (the same ones used in development).
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# The code finds config/ and data/ relative to the repository root (see app/core/paths.py),
# so the layout inside the image is /app/backend (code), /app/config and /app/data (volumes).
WORKDIR /app/backend

# Dependencies first: this layer is rebuilt only when pyproject.toml or uv.lock change.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

ENV PATH="/app/backend/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

EXPOSE 8000

# Bring the database up to date, then start the API. Migrations are safe to repeat.
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]

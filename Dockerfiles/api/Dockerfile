FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY uv.lock /app/uv.lock
RUN uv sync --no-cache

COPY services/clients /app/clients
COPY services/backend /app/api

ENV PYTHONPATH=/app

CMD ["uv", "run", "services/routes/matomo.py", "--host", "0.0.0.0", "--reload", "--port", "8002"]
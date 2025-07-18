FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

COPY apps/pyproject.toml /app/pyproject.toml
COPY apps/uv.lock /app/uv.lock
RUN cd apps/ && uv sync --no-cache

COPY apps/clients /app/clients
COPY apps/api /app/api

ENV PYTHONPATH=/app

CMD ["uv", "run", "apps/api/routes/matomo.py", "--host", "0.0.0.0", "--reload", "--port", "8002"]
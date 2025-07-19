FROM docker.io/python:3.13-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONPATH=/app
WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
COPY pyproject.toml pyproject.toml
COPY uv.lock uv.lock
RUN uv sync --no-cache --all-groups

COPY api/general/ /app/api/general/
COPY shared/ /app/shared/

CMD ["uv", "run", "api/general/main.py", "--reload", "--host", "0.0.0.0", "--port", "8000"]

# CMD ["sleep", "infinity"]

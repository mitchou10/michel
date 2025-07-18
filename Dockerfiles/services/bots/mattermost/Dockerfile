FROM python:3.13-slim as builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
ENV DEBIAN_FRONTEND=noninteractive
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy


WORKDIR /app

COPY apps/pyproject.toml /app/pyproject.toml
COPY apps/uv.lock /app/uv.lock
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-editable --group bot-mattermost --no-dev 
RUN uv cache clean hatch

COPY apps/clients /app/clients
COPY apps/commands /app/commands/
COPY apps/services /app/services
COPY apps/src /app/src
# COPY services/__init__.py /app/services/__init__.py
# COPY services/bots/__init__.py /app/services/bots/__init__.py
COPY apps/tools/ /app/tools/
# COPY services/bots/mattermost/ /app/services/bots/mattermost

ENV PYTHONPATH=/app

CMD ["uv", "run", "apps/services/bots/mattermost/bot.py", "--reload", "--host", "0.0.0.0", "--port", "8000"]
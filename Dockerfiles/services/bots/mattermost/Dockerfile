FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY uv.lock /app/uv.lock
RUN uv sync --no-cache --group bot-mattermost

COPY ./src /app/src
COPY services/__init__.py /app/services/__init__.py
COPY services/bots/__init__.py /app/services/bots/__init__.py
COPY services/bots/mattermost/__init__.py /app/services/bots/mattermost
COPY services/bots/mattermost/ /app/services/bots/mattermost

ENV PYTHONPATH=/app

CMD ["uv", "run", "services/bots/mattermost/bot.py"]
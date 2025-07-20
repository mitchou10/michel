FROM python:3.13-slim 
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app

COPY packages/pyproject.toml /app
COPY packages/uv.lock /app
COPY packages/.python-version /app

RUN uv sync --group rag-api --group rag-core --group shared-database

COPY packages/rag /app/rag
COPY packages/shared/database /app/shared/database
COPY packages/shared/schemas /app/shared/schemas
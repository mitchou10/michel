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
ENV PYTHONPATH=PYTHONPATH:/app


CMD [ "uv", "run", "uvicorn", "rag.api.main:app", "--host", "0.0.0.0", "--port", "5000", "--reload"]
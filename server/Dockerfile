FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PIP_ROOT_USER_ACTION=ignore

COPY pyproject.toml .
RUN uv sync

COPY app/ ./app/
COPY data/ ./data/

RUN mkdir -p /app/data

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

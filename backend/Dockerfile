# One image recipe for every Python service: docker build --build-arg SERVICE=network -f backend/Dockerfile .
FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /src
COPY backend .
ARG SERVICE
RUN --mount=type=cache,target=/root/.cache/uv \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    uv sync --locked --no-default-groups --no-editable --package "yaviene-${SERVICE}"

FROM python:3.13-slim
RUN useradd --system --no-create-home app
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY data/network.json data/network.json
ARG SERVICE
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 SERVICE=${SERVICE}
USER app
CMD ["sh", "-c", "exec python -m $SERVICE"]

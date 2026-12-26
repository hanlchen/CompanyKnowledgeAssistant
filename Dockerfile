# One image for both tasks. The API runs rag.api.serve, the chat runs rag.chat.start.
FROM ghcr.io/astral-sh/uv:0.14-python3.12-trixie-slim AS build
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY README.md ./
COPY src ./src
RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim-trixie
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && pip uninstall -y pip \
    && useradd --uid 10001 --create-home app
WORKDIR /app
COPY --from=build /app/.venv ./.venv
COPY config ./config
COPY .streamlit/config.toml ./.streamlit/config.toml
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# On AWS this is the only place that can be written to.
VOLUME /tmp
USER app
CMD ["python", "-m", "rag.api.serve"]

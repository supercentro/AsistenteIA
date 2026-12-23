# Scoring image of change rag-evaluation-framework: run by hand, never part of the product stack.
# Needs the locally built worker image (it holds the embedding model).
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.9 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/eval UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1 UV_CONCURRENT_DOWNLOADS=4 UV_HTTP_TIMEOUT=120
WORKDIR /e
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY --from=asistenteia-worker:latest /opt/models /opt/models
ENV PATH="/opt/eval/bin:$PATH" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 RAGAS_DO_NOT_TRACK=true PYTHONDONTWRITEBYTECODE=1

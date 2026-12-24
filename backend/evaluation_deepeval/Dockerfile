# Scoring image of change deepeval-answer-correctness: run by hand, never part of the product stack.
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.9 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/eval UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1 UV_CONCURRENT_DOWNLOADS=4 UV_HTTP_TIMEOUT=120
WORKDIR /e
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
ENV PATH="/opt/eval/bin:$PATH" DEEPEVAL_TELEMETRY_OPT_OUT=1 DEEPEVAL_DISABLE_DOTENV=1 DEEPEVAL_FILE_SYSTEM=READ_ONLY PYTHONDONTWRITEBYTECODE=1

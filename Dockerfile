FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/tmp/huggingface \
    HF_HUB_DISABLE_SYMLINKS_WARNING=1 \
    GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_ANALYTICS_ENABLED=False \
    PATH="/app/.venv/bin:$PATH"

# System dependencies for audio I/O (soundfile) and media handling
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast, reproducible Python dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Install torch-free CPU dependencies (+ PDF extraction) first for better layer caching
COPY pyproject.toml uv.lock README_PYPI.md LICENSE ./
RUN uv sync --no-dev --extra pdf --no-install-project

# Copy application source & assets (including bundled sample voices)
COPY config.yaml ./
COPY src ./src
COPY apps ./apps
COPY examples ./examples

# Install local package in editable/non-dev mode
RUN uv sync --no-dev --extra pdf

EXPOSE 7860

CMD ["python", "-m", "apps.gradio_main"]

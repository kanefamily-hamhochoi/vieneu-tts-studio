FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/tmp/huggingface \
    HF_HUB_DISABLE_SYMLINKS_WARNING=1 \
    GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_ANALYTICS_ENABLED=False \
    VIENEU_LOW_MEM=1 \
    OMP_NUM_THREADS=2 \
    MALLOC_ARENA_MAX=2 \
    PATH="/app/.venv/bin:$PATH"

# System dependencies for audio I/O (soundfile) and media handling
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast Python package installation
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Create isolated venv and copy project source
COPY pyproject.toml README_PYPI.md LICENSE config.yaml ./
COPY src ./src
COPY apps ./apps
COPY examples ./examples

# Install ONLY the lightweight torch-free CPU core + PDF support (skips legacy/GPU extras)
RUN uv venv /app/.venv && \
    uv pip install --python /app/.venv/bin/python --no-cache ".[pdf]"

EXPOSE 7860

CMD ["python", "-m", "apps.gradio_main"]

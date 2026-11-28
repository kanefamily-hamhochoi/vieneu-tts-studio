# Node.js >= 22 is required by the HyperFrames CLI (MP4 video tab); copied from the official image.
FROM node:22-bookworm-slim AS node

FROM python:3.12-slim

# Set WITH_VIDEO=0 on <=1GB RAM cloud plans (e.g. Railway Trial) to skip Chromium/HyperFrames (~350 MB lighter).
# Keep WITH_VIDEO=1 on >=2GB RAM hosts to enable the full TikTok/YouTube MP4 Video Studio tab.
ARG WITH_VIDEO=1
ARG HYPERFRAMES_VERSION=0.9.104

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

# MP4 video tab: Node 22 + HyperFrames CLI + Debian Chromium (pulls in all its shared libs)
# + a font with full Vietnamese coverage as offline fallback for Google Fonts.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
ENV HYPERFRAMES_BROWSER_PATH=/usr/bin/chromium \
    HYPERFRAMES_WORKERS=1 \
    CHROMIUM_FLAGS="--no-sandbox --disable-dev-shm-usage --disable-gpu" \
    DO_NOT_TRACK=1
RUN if [ "$WITH_VIDEO" = "1" ]; then \
        ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && \
        ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx && \
        apt-get update && apt-get install -y --no-install-recommends chromium fonts-dejavu-core && \
        rm -rf /var/lib/apt/lists/* && \
        npm install -g --omit=dev "hyperframes@${HYPERFRAMES_VERSION}" && \
        npm cache clean --force && \
        hyperframes --version; \
    fi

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

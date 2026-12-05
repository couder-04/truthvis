# TruthVis: offline pipeline + pytest. No API key is stored in the image.
# Optional Gemini evaluation: pass GEMINI_API_KEY at `docker run` time only.
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SOURCE_DATE_EPOCH=0 \
    MPLBACKEND=Agg \
    PYTHONHASHSEED=0 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Fonts help Matplotlib render labels consistently inside slim images.
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml requirements.txt README.md LICENSE ./
COPY truthvis/ truthvis/
COPY tests/ tests/
COPY scripts/ scripts/

RUN pip install --no-cache-dir -U pip \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e . --no-deps

# Default command: pytest, then the no-key mock pipeline.
# Gemini stays off unless GEMINI_API_KEY is provided at runtime.
CMD ["bash", "scripts/docker-entrypoint.sh"]

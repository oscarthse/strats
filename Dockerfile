# ------------------------------
# 1. Base image with Python 3.11
# ------------------------------
FROM python:3.11-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# ------------------------------
# 2. Install uv
# ------------------------------
RUN pip install uv

# ------------------------------
# 3. Set work directory
# ------------------------------
WORKDIR /app

# ------------------------------
# 4. Copy project files
# ------------------------------
COPY pyproject.toml uv.lock ./
COPY src ./src

# ------------------------------
# 5. Install dependencies using uv
# ------------------------------
RUN uv sync --frozen

# ------------------------------
# 6. Make src visible as package root
# ------------------------------
ENV PYTHONPATH="/app/src:$PYTHONPATH"

# ------------------------------
# 7. Entrypoint (run orchestrator)
# ------------------------------
CMD ["uv", "run", "python", "-m", "strats.main"]

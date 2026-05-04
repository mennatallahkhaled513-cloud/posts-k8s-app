# ──────────────────────────────────────────────────────────────────
# Stage 1 – dependency builder (installs packages into a venv)
# ──────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Security: run as non-root during build
WORKDIR /app

# Install build dependencies, then clean up in the same layer
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements first (layer-cache friendly)
COPY app/requirements.txt .

# Create a virtual environment and install into it
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt


# ──────────────────────────────────────────────────────────────────
# Stage 2 – lean runtime image
# ──────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL maintainer="your-email@example.com"
LABEL org.opencontainers.image.title="posts-api"
LABEL org.opencontainers.image.description="Scalable Posts CRUD API"

# Security: create a dedicated non-root user
RUN groupadd --system appgroup && \
    useradd  --system --gid appgroup --no-create-home appuser

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application source
COPY app/ .

# Ownership
RUN chown -R appuser:appgroup /app

USER appuser

# Expose HTTP port
EXPOSE 8000

# Health-check so Kubernetes/Docker knows when the container is ready
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Use exec form to receive OS signals properly (graceful shutdown)
CMD ["uvicorn", "main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--log-level", "info"]

# CustomerSupport OpenEnv — Production Dockerfile
# Runs as non-root user (appuser) per security requirements.
# Includes HEALTHCHECK for HuggingFace Space ping gate.

FROM python:3.11-slim

# ---- System deps ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ---- Non-root user (security hardening) ----
RUN useradd --create-home --shell /bin/bash appuser
WORKDIR /app

# ---- Dependencies ----
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ---- Source code ----
COPY . .

# Ensure the src package is importable
RUN pip install --no-cache-dir -e . 2>/dev/null || true

# ---- Permissions ----
RUN chown -R appuser:appuser /app
USER appuser

# ---- Expose port ----
EXPOSE 7860

# ---- Health check (required for HF Spaces ping gate) ----
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:7860/health || exit 1

# ---- Entrypoint ----
CMD ["uvicorn", "src.envs.customer_support.server.app:app", \
     "--host", "0.0.0.0", \
     "--port", "7860", \
     "--workers", "1", \
     "--log-level", "info"]

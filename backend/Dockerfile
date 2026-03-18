# ─── Stage 1: Builder ───────────────────────────────────────────────────────
FROM python:3.11-alpine AS builder

WORKDIR /build

# Install build deps needed to compile some Python packages
RUN apk add --no-cache gcc musl-dev libpq-dev

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ─── Stage 2: Runtime ───────────────────────────────────────────────────────
FROM python:3.11-alpine AS runtime

# Only install the shared library psycopg2 needs at runtime
RUN apk add --no-cache libpq

# Create non-root user
RUN addgroup -S appgroup && adduser -S appuser -G appgroup

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY main.py .

# Switch to non-root user
USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# Build stage
FROM python:3.11.9-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Runtime stage
FROM python:3.11.9-slim

WORKDIR /app

# Install runtime dependencies (includes postgresql-client for pg_isready)
RUN apt-get update && apt-get install -y \
    libpq5 \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies from builder
COPY --from=builder /root/.local /root/.local

# Set PATH to use local pip installations
ENV PATH=/root/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Copy application code
COPY src /app

# Expose port
EXPOSE 7000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:7000/health')" || exit 1

# Run application with inline commands
CMD sh -c "echo 'Waiting for PostgreSQL to be ready...' && \
    while ! pg_isready -h postgres -p 5432 -U postgres > /dev/null 2>&1; do sleep 1; done && \
    echo 'PostgreSQL is ready!' && \
    echo 'Creating database schema...' && \
    python scripts/create_schema.py --echo-sql && \
    echo 'Inserting sample data...' && \
    python scripts/insert_sample_data.py && \
    echo 'Starting FastAPI server...' && \
    exec uvicorn app:app --host 0.0.0.0 --port 7000"

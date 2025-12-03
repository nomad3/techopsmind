# Dockerfile for Integral SRE Assistant
# Multi-stage build for optimized image size

# Stage 1: Builder
FROM python:3.11-slim as builder

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
ENV POETRY_VERSION=1.7.1
ENV POETRY_HOME=/opt/poetry
ENV POETRY_NO_INTERACTION=1
ENV POETRY_VIRTUALENVS_IN_PROJECT=1
ENV POETRY_VIRTUALENVS_CREATE=1
RUN curl -sSL https://install.python-poetry.org | python3 -

# Add Poetry to PATH
ENV PATH="$POETRY_HOME/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml poetry.lock ./

# Install dependencies (without dev dependencies)
RUN poetry install --no-dev --no-root

# Stage 2: Runtime
FROM python:3.11-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 sre && \
    mkdir -p /app /data && \
    chown -R sre:sre /app /data

# Set working directory
WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder --chown=sre:sre /app/.venv /app/.venv

# Copy application code
COPY --chown=sre:sre integral_sre ./integral_sre
COPY --chown=sre:sre pyproject.toml poetry.lock README.md ./
COPY --chown=sre:sre docs ./docs

# Create data directories
RUN mkdir -p \
    integral_sre/data/knowledge_base \
    integral_sre/data/historical \
    /data/logs \
    /data/knowledge_base \
    /data/historical && \
    chown -R sre:sre integral_sre/data /data

# Switch to non-root user
USER sre

# Add virtual environment to PATH
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app:$PYTHONPATH"

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV LOG_LEVEL=INFO

# Expose port for MCP server (if we add HTTP endpoint)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from integral_sre.utils import logger; logger.info('Health check OK')" || exit 1

# Default command: run MCP server
CMD ["python", "-m", "integral_sre.mcp_server"]

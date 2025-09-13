# Fair Maps - Production Deployment
# Multi-stage Docker build for optimized production image

# Stage 1: Base Python environment
FROM python:3.9-slim as base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    gdal-bin \
    libgdal-dev \
    libproj-dev \
    libspatialindex-dev \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set GDAL environment variables
ENV CPLUS_INCLUDE_PATH=/usr/include/gdal
ENV C_INCLUDE_PATH=/usr/include/gdal

# Stage 2: Development dependencies
FROM base as development

# Install development packages
RUN pip install --upgrade pip setuptools wheel

# Copy requirements first for better caching
COPY requirements.txt /app/requirements.txt
WORKDIR /app

# Install Python dependencies
RUN pip install -r requirements.txt

# Copy application code
COPY . /app/

# Create necessary directories
RUN mkdir -p /app/data/raw /app/data/processed /app/models/saved /app/logs

# Stage 3: Production
FROM base as production

# Create non-root user
RUN groupadd -r fairmap && useradd -r -g fairmap -d /app fairmap

# Install only production packages
RUN pip install --upgrade pip setuptools wheel

# Copy requirements and install
COPY requirements.txt /app/requirements.txt
WORKDIR /app
RUN pip install --no-dev -r requirements.txt

# Copy application code
COPY --chown=fairmap:fairmap . /app/

# Create necessary directories with proper permissions
RUN mkdir -p /app/data/raw /app/data/processed /app/models/saved /app/logs && \
    chown -R fairmap:fairmap /app

# Switch to non-root user
USER fairmap

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Default command
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# Ultra-lightweight Dockerfile - NO ML models, uses mock scoring
# Image size: ~500MB instead of 5GB+
# This replaces the heavy Dockerfile to fit Railway's 4GB limit

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive
ENV USE_MOCK_SCORING=true

# Install only essential system dependencies (no ML libs needed)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Upgrade pip
RUN pip install --upgrade pip setuptools wheel

# Copy ultra-lightweight requirements
COPY requirements-ultra-light.txt /app/requirements.txt

# Install dependencies (fast, ~2 minutes)
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app /app/app

WORKDIR /app/app

EXPOSE $PORT

CMD python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120

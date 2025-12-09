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
COPY server/requirements-ultra-light.txt /app/requirements.txt

# Install dependencies (fast, ~2 minutes)
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (models excluded via .dockerignore)
COPY server/app /app/app

# Remove models directory if it was accidentally copied (not needed for mock scoring)
RUN rm -rf /app/app/models || true

# Create startup script with better error handling
RUN echo '#!/bin/bash\nset -e\necho "=== Starting Django Application ==="\necho "Current directory: $(pwd)"\necho "Python version: $(python --version)"\necho "PORT: ${PORT:-8000}"\necho "DJANGO_SETTINGS_MODULE: ${DJANGO_SETTINGS_MODULE:-core.settings}"\ncd /app/app\necho "Changed to: $(pwd)"\necho "=== Checking Django configuration ==="\npython manage.py check --deploy || echo "WARNING: Django check failed, but continuing..."\necho "=== Running migrations ==="\npython manage.py migrate || echo "WARNING: Migration failed, continuing..."\necho "=== Starting Gunicorn ==="\necho "Binding to 0.0.0.0:${PORT:-8000}"\necho "Gunicorn will start now..."\nexec gunicorn core.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120 --access-logfile - --error-logfile - --log-level debug --capture-output --max-requests 1000 --max-requests-jitter 50' > /start.sh && chmod +x /start.sh

WORKDIR /app/app

EXPOSE $PORT

CMD ["/start.sh"]


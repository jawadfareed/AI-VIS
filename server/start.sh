#!/bin/bash
set -e

echo "=== Starting AI-VIS Backend ==="

# Change to app directory
cd /app/app || cd app || exit 1

# Create staticfiles directory
echo "Creating staticfiles directory..."
mkdir -p staticfiles

# Verify critical packages are installed
echo "Verifying package installation..."
python -c "import sklearn; print('✓ sklearn installed')" || echo "⚠ sklearn not available"
python -c "import sentence_transformers; print('✓ sentence-transformers installed')" || echo "⚠ sentence-transformers not available"

# Run migrations
echo "Running migrations..."
python manage.py migrate

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput || echo "⚠ collectstatic completed with warnings"

# Start Gunicorn
echo "Starting Gunicorn..."
exec gunicorn core.wsgi:application \
    --bind 0.0.0.0:${PORT:-8080} \
    --workers 2 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -


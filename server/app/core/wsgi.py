"""
WSGI config for core project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

# Use production settings if DJANGO_SETTINGS_MODULE is not set and we're in production
settings_module = os.environ.get('DJANGO_SETTINGS_MODULE', 'core.settings')
# If in production (Railway, Render, etc.), use production settings
if os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RENDER') or os.environ.get('DATABASE_URL'):
    if settings_module == 'core.settings':
        settings_module = 'core.settings_production'

os.environ.setdefault('DJANGO_SETTINGS_MODULE', settings_module)

application = get_wsgi_application()

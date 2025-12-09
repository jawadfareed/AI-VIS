"""
Production settings for AI-VIS
This file extends base settings with production-specific configurations
"""
from .settings import *
import os
from decouple import config
import dj_database_url
from urllib.parse import urlparse

# SECURITY: Override with environment variables
SECRET_KEY = config('SECRET_KEY', default=SECRET_KEY)
DEBUG = config('DEBUG', default='False') == 'True'

# ALLOWED_HOSTS from environment
ALLOWED_HOSTS_STR = config('ALLOWED_HOSTS', default='')
if ALLOWED_HOSTS_STR:
    ALLOWED_HOSTS = [host.strip() for host in ALLOWED_HOSTS_STR.split(',')]
else:
    ALLOWED_HOSTS = ['*']  # Configure properly in production

# Database configuration
DATABASE_URL = config('DATABASE_URL', default=None)
if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.parse(DATABASE_URL)
    }
else:
    # Fallback to individual settings
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('DB_NAME', default='aivis'),
            'USER': config('DB_USER', default='postgres'),
            'PASSWORD': config('DB_PASSWORD', default=''),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
        }
    }

# Redis configuration (Upstash or Railway)
REDIS_URL = config('UPSTASH_REDIS_URL', default=config('REDIS_URL', default=None))
if REDIS_URL:
    # Parse Redis URL
    parsed = urlparse(REDIS_URL)
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [(parsed.hostname, parsed.port or 6379)],
                "password": parsed.password if parsed.password else None,
            },
        },
    }
    # Update Celery broker if needed
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL

# API Keys from environment
AZURE_SPEECH_KEY = config('AZURE_SPEECH_KEY', default=AZURE_SPEECH_KEY)
AZURE_SPEECH_REGION = config('AZURE_SPEECH_REGION', default=AZURE_SPEECH_REGION)
GROQ_API_KEY = config('GROQ_API_KEY', default=GROQ_API_KEY)
HF_TOKEN = config('HF_TOKEN', default=HF_TOKEN)

# Email configuration
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default=EMAIL_HOST_USER)
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default=EMAIL_HOST_PASSWORD)

# Cloudinary configuration (for media storage)
CLOUDINARY_CLOUD_NAME = config('CLOUDINARY_CLOUD_NAME', default=None)
CLOUDINARY_API_KEY = config('CLOUDINARY_API_KEY', default=None)
CLOUDINARY_API_SECRET = config('CLOUDINARY_API_SECRET', default=None)

if CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET:
    INSTALLED_APPS += ['cloudinary_storage', 'cloudinary']
    
    # Media files configuration
    DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'
    
    # Cloudinary settings
    CLOUDINARY_STORAGE = {
        'CLOUD_NAME': CLOUDINARY_CLOUD_NAME,
        'API_KEY': CLOUDINARY_API_KEY,
        'API_SECRET': CLOUDINARY_API_SECRET,
    }
else:
    # Fallback to local media storage (not recommended for production)
    MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
    MEDIA_URL = '/media/'

# Static files (WhiteNoise for production)
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATIC_URL = '/static/'

# Add WhiteNoise middleware
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

# CORS configuration
FRONTEND_URL = config('FRONTEND_URL', default='')
if FRONTEND_URL:
    # Strip trailing slashes from URLs (CORS doesn't allow paths)
    frontend_url_clean = FRONTEND_URL.rstrip('/')
    CORS_ALLOWED_ORIGINS = [
        frontend_url_clean,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS.copy()
else:
    # Fallback - configure properly in production
    CORS_ALLOW_ALL_ORIGINS = True

# Security settings for production
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': config('DJANGO_LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
        'interviews': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}


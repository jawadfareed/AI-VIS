# Use Python 3.11 slim image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive
ENV PIP_NO_CACHE_DIR=1
# Enable mock scoring if ML libraries fail to install (code will auto-detect)
ENV USE_MOCK_SCORING=false

# Install system dependencies for ML libraries
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    libopenblas-dev \
    liblapack-dev \
    gfortran \
    libpq-dev \
    libjpeg-dev \
    zlib1g-dev \
    libpng-dev \
    libtiff-dev \
    libavcodec-dev \
    libavformat-dev \
    libswscale-dev \
    libv4l-dev \
    libxvidcore-dev \
    libx264-dev \
    libx11-dev \
    libgtk-3-dev \
    python3-dev \
    wget \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Upgrade pip
RUN pip install --upgrade pip setuptools wheel

# Copy requirements
COPY server/requirements.txt /app/requirements.txt

# Install core dependencies first
RUN pip install --no-cache-dir \
    Django==4.2.9 \
    djangorestframework==3.15.0 \
    djangorestframework-simplejwt==5.4.0 \
    django-cors-headers==4.3.1 \
    psycopg2-binary==2.9.9 \
    python-decouple==3.8 \
    python-dotenv==1.0.1 \
    gunicorn==22.0.0 \
    whitenoise==6.6.0 \
    dj-database-url==2.1.0 \
    django-cloudinary-storage==0.3.0 \
    cloudinary==1.36.0 \
    channels==4.0.0 \
    channels-redis==4.2.0 \
    redis==5.0.4 \
    daphne==4.1.2 \
    PyPDF2==3.0.1 \
    python-docx==1.0.1 \
    Pillow==10.3.0

# Install speech and basic ML
RUN pip install --no-cache-dir \
    azure-cognitiveservices-speech==1.38.0 \
    librosa==0.10.2 \
    soundfile==0.12.1 \
    pydub==0.25.1 \
    numpy==1.26.4 \
    scipy==1.13.0 \
    scikit-learn==1.4.2

# Install OpenCV - using valid version
RUN pip install --no-cache-dir opencv-python==4.9.0.80

# Install MediaPipe
RUN pip install --no-cache-dir mediapipe==0.10.8

# Install PyTorch first (CPU version) - needed for transformers
RUN pip install --no-cache-dir torch==2.3.0 --index-url https://download.pytorch.org/whl/cpu || echo "PyTorch installation failed, continuing..."

# Install TensorFlow (CPU version)
RUN pip install --no-cache-dir tensorflow==2.17.0 || echo "TensorFlow installation failed, continuing..."

# Install dlib (needs cmake and additional dependencies)
# dlib can be problematic, so we try with extended timeout and continue on failure
RUN pip install --no-cache-dir --timeout=1000 dlib==19.24.2 || (echo "dlib installation failed, continuing..." && pip install --no-cache-dir dlib || true)

# Install other CV libraries (these may depend on tensorflow/torch)
RUN pip install --no-cache-dir mtcnn==0.1.1 || echo "mtcnn installation failed, continuing..."
RUN pip install --no-cache-dir retinaface==0.0.13 || echo "retinaface installation failed, continuing..."

# Install NLP libraries (transformers needs torch, which we installed earlier)
RUN pip install --no-cache-dir transformers==4.43.0 || echo "transformers installation failed, continuing..."
RUN pip install --no-cache-dir huggingface-hub==0.22.2 || echo "huggingface-hub installation failed, continuing..."
RUN pip install --no-cache-dir groq==0.4.3 || echo "groq installation failed, continuing..."

# Install spacy separately (may need model download)
RUN pip install --no-cache-dir spacy==3.8.0 || echo "spacy installation failed, continuing..."

# Install sentence-transformers (depends on transformers and torch)
RUN pip install --no-cache-dir sentence-transformers==3.0.1 || echo "sentence-transformers installation failed, continuing..."

# Copy application code
COPY server/app /app/app

# Set working directory to app
WORKDIR /app/app

# Expose port
EXPOSE $PORT

# Run migrations and start server
CMD python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120


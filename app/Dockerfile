# ================================
#  MULTI-STAGE DOCKERFILE
#  AI Food Ordering Agent
# ================================

# ---------- BASE STAGE ----------
FROM python:3.10-slim AS base

# Environment setup
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app"

# Install system dependencies (including PortAudio, FFmpeg, and compilers for PyAudio)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    portaudio19-dev \
    ffmpeg \
    libsndfile1 \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for efficient caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    python -c "import pyaudio; print('✅ PyAudio imported successfully!')" || (echo '❌ PyAudio failed to import' && exit 1)

# Copy application code
COPY . .

# Create essential directories
RUN mkdir -p /app/data /app/logs /app/uploads

# ================================
#  BACKEND STAGE
# ================================
FROM base AS backend
EXPOSE 8000

# Health check for FastAPI backend
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start the FastAPI backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ================================
#  FRONTEND STAGE (Streamlit)
# ================================
FROM base AS frontend
EXPOSE 8501

# Health check for Streamlit
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Start the Streamlit frontend
CMD ["streamlit", "run", "frontend/streamlit_app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]

# ================================
#  WORKER STAGE (Celery)
# ================================
FROM base as worker
CMD ["celery", "-A", "app.celery_app", "worker", "--loglevel=info"]

# ================================
#  DEVELOPMENT STAGE
# ================================
FROM base AS development
COPY requirements-dev.txt .

# Install dev dependencies
RUN pip install --no-cache-dir -r requirements-dev.txt && \
    pip install --no-cache-dir jupyter ipython

EXPOSE 8000 8501 8888
CMD ["bash"]

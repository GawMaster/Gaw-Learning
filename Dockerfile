# Use a lightweight, official Python runtime
FROM python:3.12-slim

# Prevent Python from writing .pyc files and enable unbuffered logging for Docker logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKDIR=/app

WORKDIR /app

# Install system dependencies (netcat for network checks, build tools if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    netcat-openbsd \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy and install dependencies first (caches Docker layer)
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . /app/

# Expose Flask port
EXPOSE 5000

# Launch Gunicorn with CPU and RAM optimizations
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "300", "app:app"]
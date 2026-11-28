FROM python:3.12-slim

# Prevent Python buffer delays & bytecode compilation
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKDIR=/app

WORKDIR /app

# Copy and install dependencies first (caches pip layer for fast rebuilds)
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . /app/

EXPOSE 5000

# Use factory function entrypoint app:create_app() and 300s timeout for CPU inference
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "300", "app:create_app()"]
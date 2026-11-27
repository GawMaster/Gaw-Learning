FROM python:3.12-slim

# Copy uv binary for fast dependency installation
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Create non-root system user and group
RUN groupadd --system app && useradd --system --gid app app

# Install Python dependencies using uv directly into system Python
COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

# Copy source code with non-root ownership
COPY --chown=app:app . .

# Ensure upload directory exists with non-root write permissions
RUN mkdir -p uploads/books uploads/covers && \
    chown -R app:app uploads

USER app

EXPOSE 5000

# Use "app:create_app()" for factory pattern, or "app:app" for direct module instance
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:create_app()"]
# Python base image
FROM python:3.11-slim

# System deps: curl for Playwright installer, and common libs
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       curl ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONIOENCODING=UTF-8

WORKDIR /app

# Install Python deps first (leverage Docker layer cache)
COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Install Playwright browser and its OS deps
RUN python -m playwright install --with-deps chromium

# Copy project files
COPY . .

# Expose API port
EXPOSE 8080

# Default command runs the FastAPI server
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8080"]


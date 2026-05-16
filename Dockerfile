FROM python:3.11-slim

# Keep Python output unbuffered
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system deps needed by some image libs (Pillow, reportlab, etc.)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       libjpeg-dev \
       zlib1g-dev \
       libfreetype6-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for Docker layer caching
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . /app

# Expose dashboard port
EXPOSE 8050

# Default to running the dashboard. Compose overrides this for ETL service.
CMD ["python", "-m", "dashboard.app"]

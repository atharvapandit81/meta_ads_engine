FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by Playwright Chromium & FFmpeg
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget gnupg ca-certificates ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install chromium --with-deps

COPY . .

# Ensure SQLite demo DB exists at build time if not mounted
RUN python3 seed_meta_data.py

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

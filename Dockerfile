FROM python:3.11-slim

# -------------------------------
# Base configuration
# -------------------------------
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# -------------------------------
# Python dependencies
# -------------------------------
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# -------------------------------
# Application code (EXPLICIT)
# -------------------------------
# Copy app package explicitly
COPY app /app/app

# 🔎 Build-time verification (CRITICAL)
RUN echo "=== BUILD FILE TREE ===" && \
    ls -R /app/app/scripts

# -------------------------------
# Security hardening
# -------------------------------
RUN useradd -m -u 1000 gatepath && \
    chown -R gatepath:gatepath /app

USER gatepath

# -------------------------------
# Runtime
# -------------------------------
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

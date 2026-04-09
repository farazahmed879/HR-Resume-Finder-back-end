# ==========================================
# HR Resume Chatbot — Backend Dockerfile
# ==========================================
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for document parsing
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create resumes directory if it doesn't exist
RUN mkdir -p /app/resumes

# Production environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_ENV=production
ENV ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5000

# Non-root user for security
RUN adduser --disabled-password --gecos "" appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 5000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000", "--workers", "2"]

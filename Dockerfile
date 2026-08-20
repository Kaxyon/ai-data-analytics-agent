FROM python:3.13-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pydantic-settings psycopg[binary]

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Create data directory for sqlite/uploads fallback
RUN mkdir -p data/uploads

# Run migrations and then start uvicorn
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]

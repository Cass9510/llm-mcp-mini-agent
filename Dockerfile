
# LLM MCP Mini Agent
# Python 3.12 + Node.js 20 for MCP filesystem integration.

FROM python:3.12-slim

# Install Node.js 20 for npx and the MCP filesystem server.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && apt-get purge -y curl gnupg \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application, tests and sample data.
COPY app.py .
COPY datos-prueba/ ./datos-prueba/
COPY tests/ ./tests/

ENV PYTHONUNBUFFERED=1

# OpenRouter configuration is supplied through environment variables.
# Never include API keys in the Docker image.

CMD ["python", "app.py", "Lee nota.txt y dime qué dice"]

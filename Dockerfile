FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PF_DATA_DIR=/data

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy the application.
COPY pyproject.toml README.md ./
COPY proposal_factory ./proposal_factory

# Persist generated artifacts / exports / index outside the image.
VOLUME ["/data"]
EXPOSE 8000

# Default: run the web application. Override CMD to use the CLI, e.g.
#   docker run --rm proposal-factory python -m proposal_factory seed --documents 1000
CMD ["python", "-m", "proposal_factory", "serve", "--host", "0.0.0.0", "--port", "8000"]

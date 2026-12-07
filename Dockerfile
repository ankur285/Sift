# Sift: the React front end and the FastAPI backend in one container (Hugging Face Spaces, Docker SDK).
# Build: docker build -t sift .   Run: docker run -p 7860:7860 -e ANTHROPIC_API_KEY=... sift

# 1. Build the front end.
FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# 2. Python runtime.
FROM python:3.13-slim
# Spaces run the container as user 1000; give it a home it can write to.
RUN useradd -m -u 1000 user
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/app/models

COPY requirements-api.txt ./
RUN pip install --no-cache-dir -r requirements-api.txt
# Download the embedding model at build time so the first Ask doesn't wait for it.
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"

COPY sift/ sift/
COPY api/ api/
COPY data/ data/
COPY --from=web /web/dist web/dist
RUN chown -R user /app
USER user

EXPOSE 7860
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--forwarded-allow-ips", "*"]

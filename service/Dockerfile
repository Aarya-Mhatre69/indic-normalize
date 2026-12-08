# Nirnay: the API plus the built web app. Python + Tesseract 5 (Marathi, Hindi, English).
# From the repo root:  docker compose up --build
FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web ./
RUN npm run build

FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-mar tesseract-ocr-hin tesseract-ocr-eng \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
COPY service ./service
RUN uv sync --frozen --package nirnay --no-dev --no-cache
COPY --from=web /web/dist ./web-dist
ENV PATH=/opt/venv/bin:$PATH NIRNAY_DATA=/data NIRNAY_WEB=/app/web-dist
EXPOSE 8000
CMD ["uvicorn", "nirnay.api:app", "--host", "0.0.0.0", "--port", "8000"]

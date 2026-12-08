# Nirnay service: Python + Tesseract 5 (Marathi, Hindi, English). Build from repo root:
#   docker build -f service/Dockerfile -t nirnay .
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
RUN uv sync --frozen --package nirnay --no-dev
ENV PATH=/opt/venv/bin:$PATH NIRNAY_DATA=/data
EXPOSE 8000
CMD ["uvicorn", "nirnay.api:app", "--host", "0.0.0.0", "--port", "8000"]

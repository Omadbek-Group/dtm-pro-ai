# 1) Frontend build
FROM node:22-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# 2) Backend + tayyor sayt bitta serverda
FROM python:3.11-slim
# Test rasmini o‘qish uchun til fayllari (dvigatelning o‘zi pymupdf ichida)
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr-uzb tesseract-ocr-eng tesseract-ocr-rus && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DTM_DB=/data/dtm_pro.db
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=web /app/frontend/dist frontend/dist
RUN mkdir -p /data
WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]

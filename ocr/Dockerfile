# Build a partir da raiz do repositório:
#   docker build -f ocr/Dockerfile -t ocr-letras .
FROM python:3.12-slim

WORKDIR /app
COPY ocr/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY ocr/app.py ocr/agrupar.py ./

ENV PORT=8000
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT}"]

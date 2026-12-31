# GEMMA app only. Ollama runs natively on the host so it can use the GPU.
FROM python:3.12.5-slim
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY frontend/ /app/frontend/
RUN mkdir -p exports/pdfs exports/reports exports/images /data
ENV DATABASE_URL=sqlite+aiosqlite:////data/gemma.db
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

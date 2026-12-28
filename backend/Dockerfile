FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
COPY sql sql
COPY etl etl
COPY backend backend
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]

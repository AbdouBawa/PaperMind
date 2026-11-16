# Backend von PaperMind (FastAPI). Zusatz für den Betrieb mit Docker Compose.
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

# Die SQLite-Datei liegt in einem Volume, siehe docker-compose.yml
VOLUME ["/app/data"]
EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]

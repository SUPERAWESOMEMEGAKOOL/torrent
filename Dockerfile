# Torrent server image for Cloud Run
FROM python:3.12-slim

WORKDIR /srv
ENV PYTHONUNBUFFERED=1

COPY requirements-server.txt .
RUN pip install --no-cache-dir -r requirements-server.txt

COPY app ./app
COPY data/graph.graphml ./data/graph.graphml

# Cloud Run tells the app which port to use in $PORT (8080 if not set).
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]

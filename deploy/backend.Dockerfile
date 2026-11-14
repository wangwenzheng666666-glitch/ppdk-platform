# Backend image for the PPDK prototype.
# Build from the repository root:  docker build -f deploy/backend.Dockerfile -t ppdk-api .
FROM python:3.12-slim

WORKDIR /app

# only the dependencies, so the layer caches when source changes
RUN pip install --no-cache-dir fastapi==0.117.1 "uvicorn[standard]==0.32.1"

COPY backend ./backend

ENV PPDK_DB=/data/ppdk.db
RUN mkdir -p /data
VOLUME ["/data"]

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]

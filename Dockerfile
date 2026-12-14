# NetGuard AI - serving image (FastAPI + production model baked in)
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src:/app \
    NETGUARD_ROOT=/app \
    MODEL_DIR=/app/models/production \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY params.yaml ./
COPY src ./src
COPY app ./app
COPY data/sample/demo_traffic.csv ./data/sample/demo_traffic.csv
# The production model is pulled from Azure Blob Storage by the CD pipeline
# (or trained locally) into models/production before `docker build`.
COPY models/production ./models/production

ARG GIT_SHA=dev
ARG MODEL_VERSION=unknown
LABEL org.opencontainers.image.title="netguard-ai" \
      org.opencontainers.image.revision=$GIT_SHA \
      netguard.model.version=$MODEL_VERSION

RUN useradd --create-home --uid 10001 netguard && chown -R netguard /app
USER netguard

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/health').status==200 else 1)"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers 1 --proxy-headers"]

# GroundingSense lab station (collector + API + collection page + training).
#   docker compose up --build          (from hub/)
# Uses host networking so the nodes' UDP stream and mDNS reach the container.
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY hub/pyproject.toml hub/README.md /app/hub/
COPY hub/gsense /app/hub/gsense
COPY hub/static /app/hub/static
COPY hub/main.py /app/hub/
COPY ml/gsense_ml /app/ml/gsense_ml
COPY ml/pyproject.toml /app/ml/ 2>/dev/null || true
RUN pip install --no-cache-dir -e /app/hub && pip install --no-cache-dir scikit-learn
ENV GS_DATA_DIR=/data GS_CERT_DIR=/data/certs GS_DB_PATH=/data/gsense.db GS_MQTT=0
VOLUME ["/data"]
EXPOSE 8000 8443 5005/udp
WORKDIR /app/hub
CMD ["python", "main.py"]

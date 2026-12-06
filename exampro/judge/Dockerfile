# Judge worker image (NOT the sandbox: that is judge/sandbox/Dockerfile).
# Build context is the repo root, the worker reuses the backend's models and services:
#   docker compose -f docker-compose.yml -f docker-compose.prod.yml build judge
FROM docker:27-cli AS docker-cli

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Only the docker CLI binary: the worker talks to the host daemon through the socket.
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker

WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY backend/app backend/app
COPY judge/sandbox.py judge/worker.py judge/

# Runs as root because it needs the Docker socket, which is root-equivalent anyway:
# see docs/architecture.md section 9 (prefer rootless Docker or a socket proxy).
CMD ["python", "judge/worker.py"]

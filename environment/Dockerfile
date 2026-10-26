FROM python:3.13-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app/pyproject.toml /app/pyproject.toml
COPY app/reassign /app/reassign
COPY SPEC.md /app/SPEC.md
COPY smoke_examples /app/smoke_examples

RUN pip install --no-cache-dir -e /app

CMD ["/bin/bash"]

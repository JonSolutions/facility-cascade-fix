FROM python:3.13-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

RUN useradd --create-home --shell /usr/sbin/nologin --uid 10001 solver

COPY . /tests/
# lock everything in /tests to root by default (ground truth, hidden case
# generators, the pytest suite itself must never be readable by the
# unprivileged user that runs the agent's code) except the one small runner
# script that process actually has to exec -- it carries no ground truth or
# hidden-case logic, only plumbing to call the agent's own resolve().
RUN chmod 711 /tests \
    && find /tests -mindepth 1 -exec chmod o-rwx {} + \
    && chmod o+rx /tests/_agent_runner.py

RUN mkdir -p /app && chmod 755 /app
RUN mkdir -p /work && chown solver:solver /work && chmod 700 /work

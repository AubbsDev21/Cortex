# Stage 1 — Builder
# =============================================================================================
FROM python:3.11-slim AS builder

# set build environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VERSION=1.8.2 \
    POETRY_HOME="/opt/poetry" \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1

# add poetry to PATH
ENV PATH="$POETRY_HOME/bin:$PATH"

# install system dependencies and poetry
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && curl -sSL https://install.python-poetry.org | python3 - \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# copy dependency files first for layer caching
COPY pyproject.toml poetry.lock ./

# install dependencies only — no dev dependencies
RUN poetry install --only=main --no-root

# copy application code into the package subdirectory poetry expects
COPY . ./ecs_task_watcher/

# install the app itself
RUN poetry install --only=main


# Stage 2 — Runtime
# =======================================================================================
FROM python:3.11-slim AS runtime

# python environment variables
# This is for the python interper to ingest for performce 
# Link to doc: https://docs.python.org/3/using/cmdline.html#environment-variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # use the containers cgroups for memory limits
    PYTHONMALLOC=malloc \
    # set container memory limits
    PYTHONASYNCIODEBUG=0 \
    # virtual env path from builder
    VIRTUAL_ENV=/app/.venv \
    PATH="/app/.venv/bin:$PATH" \
    # add port settings
    PORT=8080

# no extra system dependencies needed at runtime

WORKDIR /app

# copy virtual environment and app from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/ecs_task_watcher /app/ecs_task_watcher
COPY --from=builder /app/pyproject.toml /app/pyproject.toml

# File permissions
# create a non-root user and group with specific UID/GID
RUN groupadd --gid 2000 sentinel && \
    useradd --uid 2000 --gid sentinel --no-create-home --shell /sbin/nologin sentinel

# set file ownership and permissions
RUN chown -R sentinel:sentinel /app && \
    chmod -R 550 /app && \
    chmod -R 550 /app/ecs_task_watcher

# set SGID on the app directory for new files
RUN chmod g+s /app

# switch to non-root user
USER sentinel

# liveness check — runs continuously to verify the app process is alive
# uses python stdlib so it works across all container runtimes, no curl needed
HEALTHCHECK --interval=30s \
            --timeout=10s \
            --start-period=15s \
            --retries=3 \
    CMD python -c "import urllib.request, sys; urllib.request.urlopen('http://localhost:8080/health', timeout=5)" || exit 1

# readiness check — configure /ready on the ECS target group or k8s readinessProbe
# it validates dependencies (dynamodb, anthropic) before the container accepts traffic

# expose port
EXPOSE 8080

# Entrypoint
CMD ["uvicorn", "ecs_task_watcher.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8080", \
     "--workers", "2", \
     "--no-access-log"]
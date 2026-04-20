# ECS Task Watcher

A microservice that monitors ECS failures and notifies developers.

## Getting Started

### Install Dependencies

```bash
poetry install
```

### Run Development Server

```bash
poetry shell
python -m ecs_task_watcher.main
```

Or:

```bash
poetry run python -m ecs_task_watcher.main
```

The server will start on `http://localhost:8000`

### API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Project Structure

```
ecs_task_watcher/
├── __init__.py
├── main.py           # FastAPI app entry point
├── routes/           # API route handlers
│   ├── __init__.py
└── services/         # Business logic
    └── __init__.py
```

## Environment Variables

Create a `.env` file:

```
DEBUG=false
LOG_LEVEL=INFO
AWS_REGION=us-east-1
```

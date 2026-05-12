# CLAUDE.md

## Project Overview
Platform Sentinel is an IDP service via a cli that monitors ECS task failures,
analyzes logs with AWS Bedrock, and delivers plain-English incident
summaries to developers. THis is a MVP not Production ready.

## Architecture
- Backend: FastAPI running in a Container (ECS, EKS, Docker/Podman Compose)
- CLI: Typer, poetry installation, httpx
- EventBus: EventBridge
- Storage: DynamoDB
- Notifications: SNS
- AI: AWS Bedrock (Claude)

## Tools and Dependencies
- Poetry — dependency management and virtual environment
- FastAPI — REST API framework
- Uvicorn — ASGI server to run FastAPI
- Pydantic — request/response validation and settings management
- boto3 — AWS SDK for DynamoDB, Bedrock, SNS, ECS
- httpx — HTTP client for the CLI
- Typer — CLI framework
- rich — terminal formatting and output for the CLI
- PyJWT — JWT encoding and decoding for the API Gateway authorizer
- pytest — testing
- moto — mock AWS services for local testing

## How I Use Claude Code
- Generating boilerplate Pydantic models, boto3 clients, FastAPI, Typer
- Writing unit tests against functions
- Reviewing Terraform modules for security issues
- Debugging AWS IAM permission errors
- Writing docstrings and inline comments

## What I Don't Let AI Do
- Final architecture decisions
- IAM policy definitions: I review every single one
- Anything touching secrets or credentials
- Git commits — I write all commit messages manually

## Prompting Patterns That Work Well
- "Write a pytest unit test for this function using moto to mock DynamoDB"
- "Review this Terraform module for least privilege IAM"
- "This boto3 call is returning X error, what's wrong"
- "Generate a Pydantic model for this ECSTaskEvent payload"


## Where I Had to Course Correct
- Claude suggested a class-based architecture — I steered it back to functional
- Claude added unnecessary startup/shutdown lifespan events — removed them
- Claude over-engineered the router structure — simplified to flat main.py

## File Structure
├── cli
     ├── main.py         # User front-end via cli using typer
     ├── pyproject.toml
├── ecs_task_watcher
      ├── main.py        # FastAPI app instance + all route definitions
      ├── config.py      # env vars via Pydantic BaseSettings
      ├── watcher.py     # detects ECS task failures via EventBridge
      ├── logs.py        # fetches CloudWatch logs for a failed task
      ├── analyzer.py    # sends logs to Bedrock, returns plain English summary
      ├── incidents.py   # reads and writes incidents to DynamoDB
      ├── notifier.py    # sends SNS notification when incident is created
      ├── models/
      │   ├── incident.py  # Incident, IncidentStatus Pydantic models
      │   └── events.py    # ECSTaskEvent Pydantic model
      └── core/
          ├── logger.py    # StructuredLogger class, reused across all modules
          └── errors.py    # custom exception classes, reused across all modules
├── scripts # AdHoc scrpits for local development
      └── seed_data.sh # Script that mocks data into AWS DynamoDB
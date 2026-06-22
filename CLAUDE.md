# CLAUDE.md

## Project Overview
Platform Sentinel is an IDP service via a CLI that monitors ECS task failures,
analyzes logs with AWS Bedrock, and delivers plain-English incident summaries to developers.
This is an MVP, not production ready.

## Architecture
- Backend: FastAPI running in a container (ECS, EKS, Docker/Podman Compose)
- CLI: Typer, Poetry installation, httpx
- Auth: GitHub OAuth 2.0 (web flow + device flow), PKCE, signed Cortex JWTs
- EventBus: EventBridge
- Storage: DynamoDB
- Notifications: SNS
- AI: AWS Bedrock (Claude)
- Secrets: AWS Secrets Manager (GitHub OAuth creds, JWT key, Anthropic key)

## Tools and Dependencies

### Backend (ecs_task_watcher)
- FastAPI — REST API framework
- Uvicorn — ASGI server
- Pydantic / pydantic-settings — request/response validation and env var config
- boto3 — AWS SDK for DynamoDB, Bedrock, SNS, Secrets Manager, ECS
- httpx — async HTTP client for GitHub API calls in the auth layer
- anthropic — Anthropic SDK for Bedrock log analysis
- slowapi — rate limiting middleware (10 req/min per IP)
- authlib — builds GitHub OAuth authorization URL and PKCE pair
- pyjwt — JWT encode/decode for Cortex session tokens
- itsdangerous — Starlette SessionMiddleware signing (OAuth state / CSRF)
- pygithub — GitHub API: org membership and repo collaborator checks
- python-jose — JOSE utilities
- python-dotenv — .env loading for local dev
- pip-audit — dependency vulnerability scanning

### CLI (cli)
- Typer — CLI framework
- httpx — HTTP client for all backend API calls
- rich — terminal formatting, tables, panels
- keyring — OS keychain token storage (macOS/Linux/Windows)
- authlib — OAuth client used to build the authorization URL

### Dev (both)
- pytest — testing
- black — code formatting
- ruff — linting

## How I Use Claude Code
- Generating boilerplate Pydantic models, boto3 clients, FastAPI routes, Typer commands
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
- "Write the async GitHub OAuth callback handler — state is in session, code_verifier is in session"

## Where I Had to Course Correct
- Claude suggested a class-based architecture — steered back to functional
- Claude added unnecessary startup/shutdown lifespan events — removed them (lifespan now only runs validate_github_config)
- Claude over-engineered the router structure — simplified to flat main.py
- Claude tried to put OAuth logic inside routes — moved it all to security/github_auth_helper.py

## File Structure
```
├── cli/
│   ├── pyproject.toml
│   └── cortex_cli/
│       ├── main.py          # Typer CLI — all cortex commands
│       ├── auth.py          # browser_login, device_login, has_browser
│       ├── config.py        # ~/.cortex/config read/write helpers
│       ├── token_store.py   # JWT storage: OS keychain or file fallback (chmod 600)
│       ├── helper.py        # Rich table/panel formatters for incidents
│       └── core/
│           ├── logger.py    # Structured logger + shared httpx client
│           └── errors.py    # APIError and other CLI exceptions
├── ecs_task_watcher/
│   ├── pyproject.toml
│   ├── main.py              # FastAPI app + all routes
│   ├── config.py            # env vars via Pydantic BaseSettings
│   ├── watcher.py           # orchestrates the ECS failure flow
│   ├── logs.py              # fetches CloudWatch logs for a failed task
│   ├── analyzer.py          # sends logs to Bedrock, returns plain-English summary
│   ├── incidents.py         # DynamoDB CRUD for incidents
│   ├── notifier.py          # SNS notification when incident is created
│   ├── security/
│   │   └── github_auth_helper.py  # GitHub OAuth, device flow, JWT issue/verify
│   ├── models/
│   │   ├── incident.py      # Incident, IncidentStatus Pydantic models
│   │   ├── events.py        # ECSTaskEvent Pydantic model
│   │   └── watcher.py       # watcher-layer models
│   └── core/
│       ├── logger.py        # StructuredLogger class, reused across all modules
│       └── errors.py        # custom exception classes, reused across all modules
├── scripts/
│   ├── run.sh               # builds and starts the backend container
│   └── seed_data.sh         # seeds mock incidents into DynamoDB locally
└── docker-compose.yml
```

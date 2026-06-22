# Platform Cortex

> **MVP — not production ready.**

Author: Aubre Body

Platform Cortex is an internal developer platform (IDP) service that speeds up the identification and hypothesis stage of troubleshooting and automatically generates postmortem data covering the full incident lifecycle. It watches for systems failures, pulls the logs, sends them to Claude for analysis and delivers a plain-English incident summary to your team via SNS so engineers get a readable explanation of what failed without digging through CloudWatch manually.

---

## How it works

```
ECS Task Fails
      │
      ▼
Cloudwatch Alerts
      │
      ▼
EventBridge Rule ──► POST /events/task-failure
                            │
                            ├── Creates incident in DynamoDB
                            ├── Sends SNS alert to your team
                            └── Bedrock (Claude) analyzes the logs
                                    │
                                    ▼
                          Developer runs: cortex inspect <incident-id>
                          or hits: GET /incidents/<incident-id>
```

1. An ECS task stops with a non-zero exit. EventBridge picks it up and fires a `POST /events/task-failure` to the backend.
2. The backend creates an incident record in DynamoDB, fires an SNS notification, and sends the task logs to Bedrock.
3. Bedrock returns a short plain-English summary of what went wrong.
4. The developer uses the CLI (or API directly) to inspect the incident and resolve it when done.

---

## Stack

| Layer | Tool |
|---|---|
| Backend | FastAPI + Uvicorn, running in a container |
| CLI | Typer + httpx + Rich, installed via pip/Poetry |
| Event Bus | AWS EventBridge |
| Storage | AWS DynamoDB |
| Notifications | AWS SNS |
| AI Analysis | Anthropic SDK (Claude Haiku) |
| Secrets | AWS Secrets Manager |
| Auth | PyJWT — API Gateway Lambda authorizer |
| IaC | Terraform |
| CI/CD | GitHub Actions |

---

## API Routes

| Method | Route | What it does |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/ready` | Readiness check — validates dependencies before accepting traffic |
| `POST` | `/events/task-failure` | Receives ECS task failure events from EventBridge |
| `GET` | `/incidents` | List all incidents. Supports `?status=open`, `?service_name=foo`, `?limit=50` |
| `GET` | `/incidents/{id}` | Get a single incident with its AI summary |
| `POST` | `/incidents/{id}/resolve` | Mark an incident resolved with failure reason and notes |
| `GET` | `/services` | List all services being watched |
| `GET` | `/services/{name}/incidents` | All incidents for a specific service |

---

## Project Structure

```
├── cli/
│   └── main.py              # Typer CLI — cortex commands
├── ecs_task_watcher/
│   ├── main.py              # FastAPI app + all routes
│   ├── config.py            # Env vars via Pydantic BaseSettings
│   ├── watcher.py           # Orchestrates the failure flow
│   ├── logs.py              # Fetches CloudWatch logs
│   ├── analyzer.py          # Sends logs to Bedrock, returns summary
│   ├── incidents.py         # DynamoDB CRUD for incidents
│   ├── notifier.py          # SNS notifications
│   ├── models/
│   │   ├── incident.py      # Incident + IncidentStatus Pydantic models
│   │   └── events.py        # ECSTaskEvent Pydantic model
│   └── core/
│       ├── logger.py        # Structured logger used across all modules
│       └── errors.py        # Custom exception classes
├── terraform/
│   ├── main.tf
│   └── modules/
│       ├── dynamodb/
│       └── iam/
└── scripts/
    └── seed_data.sh         # Seeds mock incidents into DynamoDB locally
```

---

## Installing the CLI

**Requirements:** Python 3.11+, pip

```bash
pip install git+https://github.com/AubbsDev21/PlatformCortex.git#subdirectory=cli
```

Verify it installed:

```bash
cortex --help
```

### Available commands

```bash
# Check if the backend is reachable
cortex health

# List incidents (optional filters)
cortex incidents
cortex incidents --status open
cortex incidents --service-name payment-service

# Get a single incident with the Bedrock summary
cortex inspect <incident-id>

# Resolve an incident
cortex resolve <incident-id> --resolved-by "your name" --notes "restarted the task"

# Simulate an ECS task failure (for local testing)
cortex trigger \
  --task-arn arn:aws:ecs:us-east-1:123456789:task/abc \
  --group "service:payment-service" \
  --reason "Exit code 1" \
  --logs "OOMKilled"
```

### Point the CLI at your backend

```bash
# Local
export BASE_URL=http://localhost:8080

# AWS (after deploying)
export BASE_URL=http://your-load-balancer-dns.us-east-1.elb.amazonaws.com
```

---

## Running the Backend

**Requirements:** Python 3.11+, Poetry, AWS credentials configured

```bash
cd ecs_task_watcher
poetry install
poetry run uvicorn ecs_task_watcher.main:app --host 0.0.0.0 --port 8080 --reload
```

The API will be at `http://localhost:8080`. Interactive docs at `http://localhost:8080/docs`.

### Required environment variables

```bash
AWS_REGION=us-east-1
DYNAMODB_TABLE_NAME=platform-cortex-incidents
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789:platform-cortex-alerts
ENV=local   # skips SSM, uses local defaults for Bedrock config
```

### Running with Docker

> **Anthropic API key required.** The key is stored in AWS Secrets Manager. The app fetches it at runtime — never pass it as a plain env var in non-local environments.

**Quick local run (key from env var, `ENV=local`):**

```bash
cd ecs_task_watcher
docker build -t platform-cortex .
docker run -p 8080:8080 \
  -e ENV=local \
  -e ANTHROPIC_API_KEY=sk-ant-... \
  -e AWS_REGION=us-east-1 \
  -e DYNAMODB_TABLE_NAME=platform-cortex-incidents \
  -e SNS_TOPIC_ARN=arn:aws:sns:... \
  platform-cortex
```

**Recommended — AWS Secrets Manager + Swarm network:**

The app fetches the Anthropic key directly from Secrets Manager when `ENV` is not `local`.
Run `mfa` first to export AWS session credentials into your shell.

```bash
# Create the network and secret
docker network create cortex-net
echo "sk-ant-..." | docker secret create anthropic_api_key -

# Run the container
docker service create \
  --name task-watcher \
  --network cortex-net \
  --secret anthropic_api_key \
  -e ANTHROPIC_API_KEY_FILE=/run/secrets/anthropic_api_key \
  -e AWS_REGION=us-east-1 \
  -e DYNAMODB_TABLE_NAME=platform-cortex-incidents \
  -e SNS_TOPIC_ARN=arn:aws:sns:... \
  -p 8080:8080 \
  platform-cortex
```

---

## Seeding local test data

```bash
chmod +x scripts/seed_data.sh
./scripts/seed_data.sh
```

This pushes mock incident records into DynamoDB so you can test the CLI and API without triggering real ECS failures.

---

## Deploying Infrastructure

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

Terraform provisions DynamoDB and the IAM role the backend container uses. EventBridge rules and SNS topics are managed separately.

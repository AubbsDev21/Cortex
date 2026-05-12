# ECS Task Watcher

A microservice that monitors ECS task failures, analyzes logs with Anthropic, and creates incidents.

---

## Backend — Run with Docker

Pull the image from GitHub Container Registry:

```bash
docker pull ghcr.io/aubbsdev21/task-watcher:latest
```

### Anthropic API Key

This service uses the Anthropic API to analyze logs. **You must supply your own API key** — get one at [console.anthropic.com](https://console.anthropic.com).

**Option 1 — pass it as an environment variable (quick local testing only):**

```bash
docker run -p 8080:8080 \
  -e ANTHROPIC_API_KEY=sk-ant-... \
  -e AWS_REGION=us-east-1 \
  -e DYNAMODB_TABLE=platform-sentinel-incidents \
  ghcr.io/aubbsdev21/task-watcher:latest
```

**Option 2 — mount it as a Docker secret (recommended):**

First create the network and the secret:

```bash
docker network create sentinel-net
echo "sk-ant-..." | docker secret create anthropic_api_key -
```

Then run the container attached to the network with the secret mounted:

```bash
docker service create \
  --name task-watcher \
  --network sentinel-net \
  --secret anthropic_api_key \
  -e ANTHROPIC_API_KEY_FILE=/run/secrets/anthropic_api_key \
  -e AWS_REGION=us-east-1 \
  -e DYNAMODB_TABLE=platform-sentinel-incidents \
  -p 8080:8080 \
  ghcr.io/aubbsdev21/task-watcher:latest
```

> Never commit your API key to source control. Add `secrets/` to your `.gitignore`.

The service starts on `http://localhost:8080`.

**Environment variables:**

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes (local) | — | Anthropic API key |
| `ANTHROPIC_MODEL_ID` | No | `claude-haiku-4-5-20251001` | Model used for log analysis |
| `ANTHROPIC_MAX_TOKENS` | No | `512` | Max tokens in the AI response |
| `ANTHROPIC_PROMPT` | No | — | System prompt prefix for log analysis |
| `AWS_REGION` | No | `us-east-1` | AWS region |
| `DYNAMODB_TABLE` | No | `platform-sentinel-incidents` | DynamoDB table name |
| `ENV` | No | `local` | Set to anything other than `local` to load the API key from Secrets Manager instead of the env var |

---

## CLI — Install via pip

Requires Python 3.11+

```bash
pip install git+https://github.com/AubbsDev21/Platform-sentinel-NGX-CodingChallenge-.git#subdirectory=cli
```

On first run the CLI creates `~/.sentinel/config` with `base_url = http://localhost:8080` as the default.
To point it at a different backend:

```bash
sentinel configure --base-url http://your-alb.us-east-1.elb.amazonaws.com
```

---

## Usage

```bash
# verify the backend is up
sentinel health

# list incidents
sentinel incidents
sentinel incidents --status open
sentinel incidents --service-name payment-service
sentinel incidents --limit 20

# inspect a single incident
sentinel inspect <incident-id>

# resolve an incident
sentinel resolve <incident-id> \
  --failure-reason "OOM kill" \
  --resolved-by "your name" \
  --notes "increased task memory to 2GB"

# simulate an ECS task failure event (local testing)
sentinel trigger \
  --task-arn arn:aws:ecs:us-east-1:123456789:task/payment-service/abc001 \
  --group "service:payment-service" \
  --reason "Essential container exited" \
  --logs "FATAL: OutOfMemoryError"
```

---

## API Docs

Available while the container is running:

- Swagger UI: `http://localhost:8080/docs`
- ReDoc: `http://localhost:8080/redoc`

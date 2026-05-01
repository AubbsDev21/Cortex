# sentinel CLI

## Install

Requires Python 3.11+

```bash
pip install git+https://github.com/AubbsDev21/Platform-sentinel-NGX-CodingChallenge-.git#subdirectory=cli
```

## Setup

```bash
export BASE_URL=http://localhost:8080
```

## Usage

```bash
sentinel health

sentinel incidents
sentinel incidents --status open
sentinel incidents --service-name payment-service

sentinel inspect <incident-id>

sentinel resolve <incident-id> --resolved-by "your name" --notes "restarted the task"

sentinel trigger \
  --task-arn arn:aws:ecs:us-east-1:123456789:task/abc \
  --group "service:payment-service" \
  --reason "Exit code 1" \
  --logs "OOMKilled"
```

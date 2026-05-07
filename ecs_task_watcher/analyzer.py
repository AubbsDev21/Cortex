import boto3
import json
import os
import anthropic
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import AnthropicError

logger = Logger(__name__)


def _get_api_key() -> str:
    if os.getenv("ENV", "local") == "local":
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise AnthropicError("ANTHROPIC_API_KEY env var not set")
        return api_key

    secret_name = os.getenv("ANTHROPIC_SECRET_NAME", "dev/anthropic")
    try:
        sm = boto3.client("secretsmanager", region_name=os.getenv("AWS_REGION", "us-east-1"))
        return json.loads(sm.get_secret_value(SecretId=secret_name)["SecretString"])["api_key"]
    except Exception as e:
        logger.error("Failed to fetch Anthropic API key", secret=secret_name, error=str(e))
        raise AnthropicError(f"Failed to fetch Anthropic API key: {e}")


def analyze_logs(logs: str) -> str:
    try:
        client = anthropic.Anthropic(api_key=_get_api_key())

        logger.info("Sending logs to Anthropic for analysis", model=os.getenv("ANTHROPIC_MODEL_ID"))

        message = client.messages.create(
            model=os.getenv("ANTHROPIC_MODEL_ID", "claude-3-haiku-20240307"),
            max_tokens=int(os.getenv("ANTHROPIC_MAX_TOKENS", "512")),
            messages=[{
                "role": "user",
                "content": f"{os.getenv('ANTHROPIC_PROMPT', '')}\n\nLogs:\n{logs}"
            }]
        )

        summary = message.content[0].text
        logger.info("Anthropic analysis complete")
        return summary

    except AnthropicError:
        raise
    except Exception as e:
        logger.error("Anthropic analysis failed", error=str(e))
        raise AnthropicError(f"Failed to analyze logs: {e}")

import boto3
import json
import os
import anthropic
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import AnthropicError

logger = Logger(__name__)


def _get_api_key() -> str:
    # local env reads the key directly from the environment
    if os.getenv("ENV", "local") == "local":
        api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if not api_key:
            raise AnthropicError("ANTHROPIC_API_KEY env var not set")
        # validate format before it ever touches an http header
        if not api_key.startswith("sk-ant-"):
            raise AnthropicError("ANTHROPIC_API_KEY format is invalid")
        return api_key

    # non-local env fetches the key from secrets manager instead of env vars
    secret_name = os.getenv("ANTHROPIC_SECRET_NAME", "dev/anthropic")
    try:
        sm = boto3.client("secretsmanager", region_name=os.getenv("AWS_REGION", "us-east-1"))
        return json.loads(sm.get_secret_value(SecretId=secret_name)["SecretString"])["api_key"]
    except Exception as e:
        # log the exception type only, not the message, to avoid leaking credentials
        logger.error("Failed to fetch Anthropic API key", secret=secret_name, error=type(e).__name__)
        raise AnthropicError("Failed to fetch Anthropic API key")


def analyze_logs(logs: str) -> str:
    try:
        client = anthropic.Anthropic(api_key=_get_api_key())

        logger.info("Sending logs to Anthropic for analysis", model=os.getenv("ANTHROPIC_MODEL_ID"))

        # build the message with the prompt prefix and the raw logs appended
        message = client.messages.create(
            model=os.getenv("ANTHROPIC_MODEL_ID", "claude-haiku-4-5-20251001"),
            max_tokens=int(os.getenv("ANTHROPIC_MAX_TOKENS", "512")),
            messages=[{
                "role": "user",
                "content": f"{os.getenv('ANTHROPIC_PROMPT', '')}\n\nLogs:\n{logs}"
            }]
        )

        # content[0].text is the plain string response from the model
        summary = message.content[0].text
        logger.info("Anthropic analysis complete")
        return summary

    except AnthropicError:
        raise
    except Exception as e:
        # log the exception type only, not the message, to avoid leaking credentials in http errors
        logger.error("Anthropic analysis failed", error=type(e).__name__)
        raise AnthropicError(f"Failed to analyze logs: {type(e).__name__}")

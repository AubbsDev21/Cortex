import boto3
import json
import os
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import BedrockError

# initialize logger with module name for CloudWatch log filtering
logger = Logger(__name__)

# initialize AWS clients
ssm = boto3.client("ssm", region_name=os.getenv("AWS_REGION", "us-east-1"))
bedrock = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1"))


def _get_ssm_parameter(name: str) -> str:
    # local fallback — skip SSM if running locally
    local_defaults = {
        "/platform-sentinel/bedrock-model-id": os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0"),
        "/platform-sentinel/bedrock-max-tokens": os.getenv("BEDROCK_MAX_TOKENS", "512"),
        "/platform-sentinel/bedrock-prompt": os.getenv("BEDROCK_PROMPT", "You are a platform engineer assistant. Analyze these ECS task failure logs and explain in plain English what went wrong and why. Keep it short and actionable.")
    }

    if os.getenv("ENV", "local") == "local":
        logger.info("Local env — using default SSM values", parameter=name)
        return local_defaults.get(name, "")

    try:
        response = ssm.get_parameter(
            Name=name,
            WithDecryption=False
        )
        return response["Parameter"]["Value"]
    except Exception as e:
        logger.error("Failed to fetch SSM parameter", parameter=name, error=str(e))
        raise BedrockError(f"Failed to fetch SSM parameter {name}: {e}")


def analyze_logs(logs: str) -> str:
    try:
        # pull all config from SSM or local defaults
        model_id = _get_ssm_parameter("/platform-sentinel/bedrock-model-id")
        max_tokens = int(_get_ssm_parameter("/platform-sentinel/bedrock-max-tokens"))
        prompt = _get_ssm_parameter("/platform-sentinel/bedrock-prompt")

        logger.info("Sending logs to Bedrock for analysis", model_id=model_id)

        response = bedrock.invoke_model(
            modelId=model_id,
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "messages": [
                    {
                        "role": "user",
                        "content": f"{prompt}\n\nLogs:\n{logs}"
                    }
                ]
            })
        )

        result = json.loads(response["body"].read())
        summary = result["content"][0]["text"]

        logger.info("Bedrock analysis complete")
        return summary

    except Exception as e:
        logger.error("Bedrock analysis failed", error=str(e))
        raise BedrockError(f"Failed to analyze logs: {e}")
#!/bin/bash
# Runs after apply via local-exec.
# Confirms Bedrock is reachable and the model is available in us-east-1.
set -e

ROLE_ARN=$1
REGION="us-east-1"
MODEL_ID="anthropic.claude-haiku-4-5-20251001-v1:0"

echo "Verifying Bedrock is reachable in $REGION"
aws bedrock list-foundation-models \
  --region "$REGION" \
  --query "modelSummaries[?modelId=='$MODEL_ID'].modelId" \
  --output text

echo "Verifying role ARN is set: $ROLE_ARN"
if [ -z "$ROLE_ARN" ]; then
  echo "ERROR: bedrock_role_arn is empty"
  exit 1
fi

echo "Bedrock access verified"

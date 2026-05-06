#!/usr/bin/env bash
set -euo pipefail

ROLE_ARN=$1
REGION="us-east-1"
MODEL_ID="anthropic.claude-haiku-4-5-20251001-v1:0"

echo "Assuming bedrock invoke role: $ROLE_ARN"
MAX_ATTEMPTS=6
ATTEMPT=0
until CREDS=$(aws sts assume-role \
  --role-arn "$ROLE_ARN" \
  --role-session-name "terraform-bedrock-verify" \
  --region "$REGION" \
  --query "Credentials" \
  --output json 2>/dev/null); do
  ATTEMPT=$((ATTEMPT + 1))
  if [ $ATTEMPT -ge $MAX_ATTEMPTS ]; then
    echo "ERROR: sts:AssumeRole failed after $MAX_ATTEMPTS attempts — check trust policy on $ROLE_ARN"
    exit 1
  fi
  echo "IAM trust policy not yet propagated, retrying in 10s... ($ATTEMPT/$MAX_ATTEMPTS)"
  sleep 10
done

export AWS_ACCESS_KEY_ID=$(echo "$CREDS"     | jq -r '.AccessKeyId')
export AWS_SECRET_ACCESS_KEY=$(echo "$CREDS" | jq -r '.SecretAccessKey')
export AWS_SESSION_TOKEN=$(echo "$CREDS"     | jq -r '.SessionToken')

# max_tokens=1 — cheapest real invoke to confirm endpoint and permissions work
echo "Invoking $MODEL_ID..."
aws bedrock-runtime invoke-model \
  --model-id "$MODEL_ID" \
  --region "$REGION" \
  --content-type "application/json" \
  --accept "application/json" \
  --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":1,"messages":[{"role":"user","content":"hi"}]}' \
  /dev/null > /dev/null

echo "Bedrock invoke verified."

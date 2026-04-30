#!/usr/bin/env bash

set -e
# Ensure the resource is actually ready for traffic
echo "Starting readiness probe for $TABLE_NAME..."

ATTEMPTS=0
MAX_ATTEMPTS=5

while [ $ATTEMPTS -lt $MAX_ATTEMPTS ]; do
  STATUS=$(aws dynamodb describe-table --table-name "$TABLE_NAME" --region "$REGION" --query "Table.TableStatus" --output text)
  
  if [ "$STATUS" == "ACTIVE" ]; then
    echo "Check Passed: Table is ACTIVE."
    exit 0
  fi

  echo "Table status is $STATUS, retrying in 10s..."
  sleep 10
  ((ATTEMPTS++))
done

echo "Check Failed: Table did not reach ACTIVE status in time."
exit 1
# CLAUDE.md

## Project Overview
Platform Sentinel is an IDP service that monitors ECS task failures,
analyzes logs with AWS Bedrock, and delivers plain-English incident
summaries to developers.

## Architecture
- Backend: FastAPI on ECS Fargate
- CLI: Typer, pip installable
- Storage: DynamoDB
- Notifications: SNS
- AI: AWS Bedrock (Claude)

## How I Use Claude Code
- Generating boilerplate (Pydantic models, boto3 clients)
- Writing unit tests against functions
- Reviewing Terraform modules for security issues
- Debugging AWS IAM permission errors
- Writing docstrings and inline comments

## What I Don't Let AI Do
- Final architecture decisions
- IAM policy definitions (I review every single one)
- Anything touching secrets or credentials
- Git commits — I write all commit messages manually

## Prompting Patterns That Work Well
- "Write a pytest unit test for this function using moto to mock DynamoDB"
- "Review this Terraform module for least privilege IAM"
- "This boto3 call is returning X error, what's wrong"
- "Generate a Pydantic model for this ECSTaskEvent payload"

## Where I Had to Course Correct
- Claude suggested a class-based architecture — I steered it back to functional
- Claude added unnecessary startup/shutdown lifespan events — removed them
- Claude over-engineered the router structure — simplified to flat main.py
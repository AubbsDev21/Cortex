from pydantic_settings import BaseSettings

class Settings(BaseSettings):
     # AWS
    aws_region: str = "us-east-1"

    # DynamoDB
    dynamodb_table: str

    # SNS
    sns_topic_arn: str

    # ECS
    ecs_cluster: str

    # Bedrock
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"

    # App
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
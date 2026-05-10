# core/errors.py
class PlatformSentinelError(Exception):
    """base error for all platform sentinel errors"""
    pass


class DynamoDBError(PlatformSentinelError):
    """raised when a DynamoDB operation fails"""
    pass


class ECSWatcherError(PlatformSentinelError):
    """raised when ECS event detection fails"""
    pass


class BedrockError(PlatformSentinelError):
    """raised when a Bedrock call fails"""
    pass


class AnthropicError(PlatformSentinelError):
    """raised when an Anthropic API call fails"""
    pass


class SNSNotificationError(PlatformSentinelError):
    """raised when an SNS notification fails"""
    pass


    #######
class CLIError(Exception):
    """base cli error"""

class APIError(CLIError):
    """raised when the backend api returns an unexpected response"""
